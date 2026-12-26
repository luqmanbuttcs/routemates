"""What happens to offers, requests, bookings and seats when one of them changes.

These functions run inside a transaction that somebody else opened and checked. They always lock in
the same order: offer, request, booking. Two people who act at the same moment then wait for each
other in a line instead of in a circle.
"""
from backend.clock import now
from backend.services.errors import UserError
from backend.services.notifications import notify

BOOKING_STEPS = {
    "PENDING": ("ACCEPTED", "REJECTED", "CANCELLED"),
    "ACCEPTED": ("CANCELLED", "COMPLETED"),
    "REJECTED": (), "CANCELLED": (), "COMPLETED": (),
}


def lock_offer(db, offer_id):
    offer = db.one("SELECT * FROM ride_offers WHERE id = %s FOR UPDATE", (offer_id,))
    if offer is None:
        raise UserError("This ride offer does not exist.")
    return offer


def lock_request(db, request_id):
    request = db.one("SELECT * FROM ride_requests WHERE id = %s FOR UPDATE", (request_id,))
    if request is None:
        raise UserError("This ride request does not exist.")
    return request


def lock_booking(db, booking_id):
    """Lock the offer, the request and then the booking itself. Returns all three."""
    ids = db.one("SELECT offer_id, request_id FROM bookings WHERE id = %s", (booking_id,))
    if ids is None:
        raise UserError("This booking does not exist.")
    offer = lock_offer(db, ids["offer_id"])
    request = lock_request(db, ids["request_id"])
    return offer, request, db.one("SELECT * FROM bookings WHERE id = %s FOR UPDATE", (booking_id,))


def set_booking_status(db, booking, status, reason=None):
    """Move a booking one step. A step that is not in BOOKING_STEPS is refused."""
    if status not in BOOKING_STEPS[booking["status"]]:
        raise UserError(f"This booking is already {booking['status'].lower()}.")
    db.run("UPDATE bookings SET status = %s, reason = %s, updated_at = %s WHERE id = %s",
           (status, reason, now(), booking["id"]))
    db.event(f"booking {booking['id']}: {booking['status']} to {status}")


def set_request_status(db, request_id, status):
    db.run("UPDATE ride_requests SET status = %s, updated_at = %s WHERE id = %s", (status, now(), request_id))
    db.event(f"request {request_id}: now {status}")


def change_seats(db, offer, change):
    """Take (-1) or give back (+1) one seat. The offer must be locked. FULL and ACTIVE follow the seats."""
    seats = offer["seats_available"] + change
    if not 0 <= seats <= offer["seats_offered"]:
        raise UserError("No seat is left in this offer.")
    offer["seats_available"] = seats
    offer["status"] = "FULL" if seats == 0 else "ACTIVE"
    db.run("UPDATE ride_offers SET seats_available = %s, status = %s, updated_at = %s WHERE id = %s",
           (seats, offer["status"], now(), offer["id"]))


def cancel_booking(db, offer, booking, reason):
    """Cancel one booking. An accepted one gives its seat back, and the student can search again."""
    was_accepted = booking["status"] == "ACCEPTED"
    set_booking_status(db, booking, "CANCELLED", reason)
    if was_accepted:
        change_seats(db, offer, +1)
        set_request_status(db, booking["request_id"], "ACTIVE")


def open_bookings(db, column, value):
    """The PENDING and ACCEPTED bookings of one offer or one request, in a fixed order."""
    if column not in ("offer_id", "request_id"):
        raise ValueError(column)
    return db.all(f"SELECT * FROM bookings WHERE {column} = %s AND status IN ('PENDING', 'ACCEPTED') "
                  "ORDER BY id FOR UPDATE", (value,))


def cancel_offer(db, offer, reason):
    """Cancel an offer with all its open bookings. The students are told and can search again."""
    if offer["status"] not in ("ACTIVE", "FULL"):
        raise UserError(f"This offer is already {offer['status'].lower()}.")
    waiting = db.all("SELECT request_id FROM bookings WHERE offer_id = %s AND status IN ('PENDING', 'ACCEPTED') "
                     "ORDER BY request_id", (offer["id"],))
    for row in waiting:
        lock_request(db, row["request_id"])
    for booking in open_bookings(db, "offer_id", offer["id"]):
        cancel_booking(db, offer, booking, reason)
        notify(db, booking["student_id"], f"The ride from {offer['start_label']} on {when(offer)} was cancelled: "
               f"{reason}", f"/student/requests/{booking['request_id']}")
    db.run("UPDATE ride_offers SET status = 'CANCELLED', updated_at = %s WHERE id = %s", (now(), offer["id"]))
    db.event(f"offer {offer['id']}: now CANCELLED")


def cancel_request(db, request_id, reason):
    """Cancel a request with all its open bookings. The drivers are told and get their seats back."""
    offers = {}
    for row in db.all("SELECT DISTINCT offer_id FROM bookings WHERE request_id = %s "
                      "AND status IN ('PENDING', 'ACCEPTED') ORDER BY offer_id", (request_id,)):
        offers[row["offer_id"]] = lock_offer(db, row["offer_id"])
    request = lock_request(db, request_id)
    if request["status"] not in ("ACTIVE", "BOOKED"):
        raise UserError(f"This request is already {request['status'].lower()}.")
    for booking in open_bookings(db, "request_id", request_id):
        if booking["offer_id"] not in offers:      # it arrived while we waited for the locks
            raise UserError("A booking of this request has just changed. Try again.")
        offer = offers[booking["offer_id"]]
        cancel_booking(db, offer, booking, reason)
        notify(db, offer["driver_id"], f"A passenger for {when(offer)} cancelled: {reason}",
               f"/driver/offers/{offer['id']}")
    set_request_status(db, request_id, "CANCELLED")


def cancel_everything(db, account_id, reason):
    """Before an account stops working: cancel its open offers and requests, so nobody waits in vain."""
    for row in db.all("SELECT id FROM ride_offers WHERE driver_id = %s AND status IN ('ACTIVE', 'FULL') ORDER BY id",
                      (account_id,)):
        cancel_offer(db, lock_offer(db, row["id"]), reason)
    for row in db.all("SELECT id FROM ride_requests WHERE student_id = %s AND status IN ('ACTIVE', 'BOOKED') "
                      "ORDER BY id", (account_id,)):
        cancel_request(db, row["id"], reason)


def when(row):
    """For example 28 Dec, 08:15."""
    return f"{row['departure_at']:%d %b, %H:%M}"
