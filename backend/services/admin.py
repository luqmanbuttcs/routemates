"""What only the Admin may do. Every change is written to audit_logs in the same transaction."""
import secrets

from backend.clock import now
from backend.services import checks, lifecycle, matching
from backend.services.accounts import end_sessions, hash_password, require
from backend.services.errors import UserError
from backend.services.notifications import notify
from backend.services.rides import BOOKING_COLUMNS, OFFER_COLUMNS, REQUEST_COLUMNS
from backend.storage.database import retry_when_busy, transaction

ROW_LIMIT = 1000

# action: (allowed old statuses, new status, needs a reason, word for the audit log)
ACCOUNT_ACTIONS = {
    "approve": (("PENDING_APPROVAL", "REJECTED"), "ACTIVE", False, "APPROVE_ACCOUNT"),
    "reject": (("PENDING_APPROVAL",), "REJECTED", True, "REJECT_ACCOUNT"),
    "suspend": (("ACTIVE",), "SUSPENDED", True, "SUSPEND_ACCOUNT"),
    "reactivate": (("SUSPENDED", "DEACTIVATED"), "ACTIVE", False, "REACTIVATE_ACCOUNT"),
    "deactivate": (("ACTIVE", "SUSPENDED"), "DEACTIVATED", True, "DEACTIVATE_ACCOUNT"),
}


def write_log(db, admin_id, action, record_type, record_id, details, reason=""):
    db.run("INSERT INTO audit_logs (admin_id, action, record_type, record_id, details, reason, created_at) "
           "VALUES (%s, %s, %s, %s, %s, %s, %s)",
           (admin_id, action, record_type, record_id, details[:300], reason or "", now()))
    db.event(f"Admin {admin_id}: {action} {record_type} {record_id}")


def clean_reason(reason, needed=True):
    return checks.text(reason, "a reason", 200) if needed or (reason or "").strip() else ""


def lock_user(db, account_id):
    """Lock a Student or Driver. The Admin account cannot be changed from the website."""
    account = db.one("SELECT * FROM accounts WHERE id = %s FOR UPDATE", (account_id,))
    if account is None or account["role"] == "ADMIN":
        raise UserError("This Student or Driver account does not exist.")
    return account


# ---- accounts ----

@retry_when_busy
def change_status(admin_id, account_id, action, reason=""):
    """Approve, reject, suspend, reactivate or deactivate an account.

    Approving a driver also approves the waiting vehicle. An account that stops working loses its
    sessions, and its open rides are cancelled so that seats and passengers are free again.
    """
    if action not in ACCOUNT_ACTIONS:
        raise UserError("Choose one of the listed actions.")
    allowed, new_status, needs_reason, word = ACCOUNT_ACTIONS[action]
    reason = clean_reason(reason, needs_reason)
    with transaction() as db:
        require(db, admin_id, "ADMIN")
        account = lock_user(db, account_id)
        if account["status"] not in allowed:
            raise UserError(f"This account is {account['status'].replace('_', ' ').lower()}, "
                            f"so you cannot {action} it.")
        db.run("UPDATE accounts SET status = %s, updated_at = %s WHERE id = %s", (new_status, now(), account_id))
        if new_status == "ACTIVE":
            if action == "approve":
                db.run("UPDATE vehicles SET status = 'ACTIVE' WHERE current_driver = %s AND status = 'PENDING'",
                       (account_id,))
            notify(db, account_id, "Your account is active. Welcome to RouteMates.", f"/{account['role'].lower()}")
        else:
            end_sessions(db, account_id)
            lifecycle.cancel_everything(db, account_id, "the account is no longer active")
        write_log(db, admin_id, word, "ACCOUNT", account_id,
                  f"{account['email']}: {account['status']} to {new_status}", reason)


@retry_when_busy
def change_role(admin_id, account_id, reason):
    """Correct a role: Student to Driver, or Driver to Student. Refused while a ride is open.

    Old rides, bookings and vehicles stay in the database. A new Driver still has to register a vehicle.
    """
    reason = clean_reason(reason)
    with transaction() as db:
        require(db, admin_id, "ADMIN")
        account = lock_user(db, account_id)
        if (db.one("SELECT id FROM ride_offers WHERE driver_id = %s AND status IN ('ACTIVE', 'FULL') LIMIT 1",
                   (account_id,))
                or db.one("SELECT id FROM ride_requests WHERE student_id = %s AND status IN ('ACTIVE', 'BOOKED') "
                          "LIMIT 1", (account_id,))):
            raise UserError("This account still has open rides. They must end or be cancelled first.")
        new_role = "DRIVER" if account["role"] == "STUDENT" else "STUDENT"
        db.run("UPDATE accounts SET role = %s, updated_at = %s WHERE id = %s", (new_role, now(), account_id))
        db.run("UPDATE vehicles SET status = 'RETIRED', retired_at = %s WHERE current_driver = %s",
               (now(), account_id))
        end_sessions(db, account_id)
        notify(db, account_id, f"The Admin changed your account to {new_role.capitalize()}.", f"/{new_role.lower()}")
        write_log(db, admin_id, "CHANGE_ROLE", "ACCOUNT", account_id,
                  f"{account['email']}: {account['role']} to {new_role}", reason)


@retry_when_busy
def reset_password(admin_id, account_id, reason):
    """Give a Student or Driver who forgot the password a random temporary one. Returns it once.

    MySQL keeps only its hash, and the audit log says that it happened, not what it is.
    """
    reason = clean_reason(reason)
    temporary = secrets.token_urlsafe(9) + "-a1"        # the ending fulfils the rules for passwords
    with transaction() as db:
        require(db, admin_id, "ADMIN")
        account = lock_user(db, account_id)
        db.run("UPDATE accounts SET password_hash = %s, updated_at = %s WHERE id = %s",
               (hash_password(temporary), now(), account_id))
        db.run("DELETE FROM login_failures WHERE email = %s", (account["email"],))
        end_sessions(db, account_id)
        notify(db, account_id, "The Admin gave you a temporary password. Change it on this page.",
               f"/{account['role'].lower()}/profile")
        write_log(db, admin_id, "RESET_PASSWORD", "ACCOUNT", account_id, account["email"], reason)
    return temporary


@retry_when_busy
def decide_vehicle(admin_id, vehicle_id, approve, reason=""):
    """Approve or reject the replacement vehicle of a driver."""
    reason = clean_reason(reason, needed=not approve)
    with transaction() as db:
        require(db, admin_id, "ADMIN")
        vehicle = db.one("SELECT * FROM vehicles WHERE id = %s FOR UPDATE", (vehicle_id,))
        if vehicle is None or vehicle["status"] != "PENDING":
            raise UserError("This vehicle is not waiting for approval.")
        db.run("UPDATE vehicles SET status = %s WHERE id = %s", ("ACTIVE" if approve else "REJECTED", vehicle_id))
        notify(db, vehicle["driver_id"], f"Your vehicle {vehicle['registration_number']} was "
               + ("approved." if approve else f"not approved: {reason}"), "/driver/vehicle")
        write_log(db, admin_id, "APPROVE_VEHICLE" if approve else "REJECT_VEHICLE", "VEHICLE", vehicle_id,
                  vehicle["registration_number"], reason)


# ---- rides ----

@retry_when_busy
def cancel_record(admin_id, kind, record_id, reason):
    """Cancel a problematic offer, request or booking, with everything that depends on it."""
    reason = clean_reason(reason)
    told = f"the Admin cancelled it ({reason})"[:200]
    with transaction() as db:
        require(db, admin_id, "ADMIN")
        if kind == "offer":
            offer = lifecycle.lock_offer(db, record_id)
            lifecycle.cancel_offer(db, offer, told)
            notify(db, offer["driver_id"], f"Your offer for {lifecycle.when(offer)}: {told}.", "/driver/offers")
        elif kind == "request":
            lifecycle.cancel_request(db, record_id, told)
            request = db.one("SELECT * FROM ride_requests WHERE id = %s", (record_id,))
            notify(db, request["student_id"], f"Your request for {lifecycle.when(request)}: {told}.",
                   "/student/requests")
        elif kind == "booking":
            offer, request, booking = lifecycle.lock_booking(db, record_id)
            lifecycle.cancel_booking(db, offer, booking, told)
            notify(db, booking["student_id"], f"Your booking for {lifecycle.when(offer)}: {told}.",
                   f"/student/requests/{request['id']}")
            notify(db, offer["driver_id"], f"A booking for {lifecycle.when(offer)}: {told}.",
                   f"/driver/offers/{offer['id']}")
        else:
            raise UserError("Choose an offer, a request or a booking.")
        write_log(db, admin_id, f"CANCEL_{kind.upper()}", kind.upper(), record_id, f"{kind} {record_id}", reason)


# ---- reading ----

def read(admin_id, sql, values=()):
    """Run a SELECT for the Admin only."""
    with transaction() as db:
        require(db, admin_id, "ADMIN")
        return db.all(sql, values)


def contains(text):
    """A LIKE value that finds this text anywhere. % and _ lose their special meaning."""
    clean = checks.storable(text).strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{clean}%"


def dashboard(admin_id):
    """The numbers on the first page, counted in one query."""
    return read(admin_id, """SELECT
        (SELECT COUNT(*) FROM accounts WHERE role = 'STUDENT') AS students,
        (SELECT COUNT(*) FROM accounts WHERE role = 'DRIVER') AS drivers,
        (SELECT COUNT(*) FROM accounts WHERE role = 'STUDENT' AND status = 'PENDING_APPROVAL') AS pending_students,
        (SELECT COUNT(*) FROM accounts WHERE role = 'DRIVER' AND status = 'PENDING_APPROVAL') AS pending_drivers,
        (SELECT COUNT(*) FROM vehicles v JOIN accounts a ON a.id = v.driver_id
            WHERE v.status = 'PENDING' AND a.status = 'ACTIVE') AS pending_vehicles,
        (SELECT COUNT(*) FROM ride_offers WHERE status IN ('ACTIVE', 'FULL')) AS active_offers,
        (SELECT COUNT(*) FROM ride_requests WHERE status = 'ACTIVE') AS active_requests,
        (SELECT COUNT(*) FROM bookings WHERE status = 'PENDING') AS pending_bookings,
        (SELECT COUNT(*) FROM bookings WHERE status = 'ACCEPTED') AS confirmed_bookings,
        (SELECT COUNT(*) FROM ride_offers WHERE status = 'COMPLETED') AS completed_rides,
        (SELECT COUNT(*) FROM accounts WHERE status = 'SUSPENDED') AS suspended_accounts""")[0]


def list_accounts(admin_id, role, status="", search=""):
    """Accounts of one role. Password hashes are never read here."""
    return read(admin_id, "SELECT a.id, a.email, a.full_name, a.role, a.status, a.created_at, v.id AS vehicle_id, "
                "v.category, v.make, v.model, v.color, v.registration_number AS plate, v.passenger_capacity, "
                "v.status AS vehicle_status "
                "FROM accounts a LEFT JOIN vehicles v ON v.current_driver = a.id "
                "WHERE a.role = %s AND (%s = '' OR a.status = %s) AND (a.full_name LIKE %s OR a.email LIKE %s) "
                f"ORDER BY a.status = 'PENDING_APPROVAL' DESC, a.id DESC LIMIT {ROW_LIMIT}",
                (role, status, status, contains(search), contains(search)))


def activity(admin_id, account_id):
    """How the bookings of one account ended, to review a complaint."""
    return read(admin_id, "SELECT b.status, COUNT(*) AS how_many, MAX(b.updated_at) AS latest FROM bookings b "
                "JOIN ride_offers o ON o.id = b.offer_id WHERE b.student_id = %s OR o.driver_id = %s "
                "GROUP BY b.status ORDER BY b.status", (account_id, account_id))


def list_offers(admin_id, status="", search=""):
    return read(admin_id, OFFER_COLUMNS + "WHERE (%s = '' OR o.status = %s) AND (a.full_name LIKE %s "
                f"OR a.email LIKE %s OR o.start_label LIKE %s) ORDER BY o.id DESC LIMIT {ROW_LIMIT}",
                (status, status, *[contains(search)] * 3))


def list_requests(admin_id, status="", search=""):
    return read(admin_id, REQUEST_COLUMNS + "WHERE (%s = '' OR r.status = %s) AND (a.full_name LIKE %s "
                f"OR a.email LIKE %s OR r.pickup_label LIKE %s) ORDER BY r.id DESC LIMIT {ROW_LIMIT}",
                (status, status, *[contains(search)] * 3))


def list_bookings(admin_id, status="", search=""):
    return read(admin_id, BOOKING_COLUMNS + "WHERE (%s = '' OR b.status = %s) AND (s.full_name LIKE %s "
                "OR s.email LIKE %s OR d.full_name LIKE %s OR d.email LIKE %s) "
                f"ORDER BY b.id DESC LIMIT {ROW_LIMIT}", (status, status, *[contains(search)] * 4))


def audit_log(admin_id, search=""):
    return read(admin_id, "SELECT l.*, a.email AS admin_email FROM audit_logs l JOIN accounts a ON a.id = l.admin_id "
                "WHERE l.action LIKE %s OR l.details LIKE %s OR l.reason LIKE %s "
                f"ORDER BY l.id DESC LIMIT {ROW_LIMIT}", (*[contains(search)] * 3,))


def compare_variants(admin_id, offer_id):
    """Run all six variants on one real offer and the requests that fit its time.

    Returns the offer and one dict per variant. Variant A comes first, because the others must give
    exactly the same answer. It is left out when it would keep the page waiting for long.
    """
    offers = read(admin_id, OFFER_COLUMNS + "WHERE o.id = %s", (offer_id,))
    if not offers:
        raise UserError("This ride offer does not exist.")
    offer = offers[0]
    requests = [request for request in read(admin_id, REQUEST_COLUMNS + "WHERE r.status IN ('ACTIVE', 'BOOKED')")
                if matching.times_fit(offer["departure_at"], request["departure_at"])]
    names = ["B", "C0", "C1", "C2", "D"]
    if len(requests) <= 60:
        names.insert(0, "A")
    results = []
    reference = None
    for name in names:
        matches, visited, milliseconds = matching.run_variant(name, offer, requests)
        answer = [(m.student.row["id"], m.pickup_metres, m.detour_metres) for m in matches]
        if reference is None:
            reference = answer
        results.append({"variant": name, "milliseconds": milliseconds, "visited": visited, "matches": matches,
                        "same": answer == reference})
    return offer, len(requests), results
