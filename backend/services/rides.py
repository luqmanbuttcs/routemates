"""Ride offers of drivers, ride requests of students, and the bookings between them.

Every function that changes something follows the same steps: check the values, open a transaction,
check the account (accounts.require), lock the rows, check that they belong to this account and are
still in the right state, and only then save.
"""
from datetime import timedelta

from backend import config
from backend.clock import now
from backend.services import checks, lifecycle, map_service, matching
from backend.services.accounts import require
from backend.services.errors import AccessError, UserError
from backend.services.notifications import notify
from backend.storage.database import DuplicateError, retry_when_busy, transaction

OFFER_COLUMNS = ("SELECT o.*, a.full_name AS driver_name, a.email AS driver_email, v.category, v.make, v.model, "
                 "v.color, v.registration_number AS plate, v.passenger_capacity FROM ride_offers o "
                 "JOIN accounts a ON a.id = o.driver_id JOIN vehicles v ON v.id = o.vehicle_id ")
REQUEST_COLUMNS = ("SELECT r.*, a.full_name AS student_name, a.email FROM ride_requests r "
                   "JOIN accounts a ON a.id = r.student_id ")
BOOKING_COLUMNS = (
    "SELECT b.*, o.driver_id, o.start_label, o.start_junction_id, o.departure_at, o.status AS offer_status, "
    "r.pickup_label, r.pickup_junction_id, r.departure_at AS wanted_at, "
    "s.full_name AS student_name, s.email AS student_email, d.full_name AS driver_name, d.email AS driver_email, "
    "v.category, v.make, v.model, v.color, v.registration_number AS plate FROM bookings b "
    "JOIN ride_offers o ON o.id = b.offer_id JOIN ride_requests r ON r.id = b.request_id "
    "JOIN accounts s ON s.id = b.student_id JOIN accounts d ON d.id = o.driver_id "
    "JOIN vehicles v ON v.id = o.vehicle_id ")


def refuse_overlap(db, table, column, account_id, departure, states, except_id=0):
    """One person cannot travel twice at about the same time. The account is locked, so two clicks wait."""
    gap = timedelta(minutes=config.TRIP_GAP_MINUTES)
    if db.one(f"SELECT id FROM {table} WHERE {column} = %s AND id <> %s AND status IN {states} "
              "AND departure_at > %s AND departure_at < %s LIMIT 1",
              (account_id, except_id, departure - gap, departure + gap)):
        raise UserError(f"You already have a trip within {config.TRIP_GAP_MINUTES} minutes of this time.")


# ---- offers ----

def check_offer(junction_id, label, departure, radius_km, detour_km):
    """The checked values of an offer, in the order of the table columns."""
    map_service.get().usable_vertex(junction_id)
    return (junction_id, checks.text(label, "the starting place", 120), checks.departure(departure),
            checks.metres(radius_km, "R, the pickup distance,", config.MAX_RADIUS_METRES),
            checks.metres(detour_km, "L, the extra distance,", config.MAX_DETOUR_METRES))


@retry_when_busy
def publish_offer(driver_id, junction_id, label, departure, seats, radius_km, detour_km):
    """Publish an offer with the driver's approved vehicle. Returns its id."""
    values = check_offer(junction_id, label, departure, radius_km, detour_km)
    with transaction() as db:
        require(db, driver_id, "DRIVER", lock="UPDATE")
        vehicle = db.one("SELECT * FROM vehicles WHERE current_driver = %s FOR SHARE", (driver_id,))
        if vehicle is None:
            raise UserError("Register a vehicle first.")
        if vehicle["status"] != "ACTIVE":
            raise UserError("Your vehicle is waiting for approval by the Admin.")
        seats = checks.whole_number(seats, "The number of seats", 1, vehicle["passenger_capacity"])
        refuse_overlap(db, "ride_offers", "driver_id", driver_id, values[2], "('ACTIVE', 'FULL')")
        offer_id = db.run(
            "INSERT INTO ride_offers (driver_id, vehicle_id, start_junction_id, start_label, departure_at, radius_m, "
            "detour_m, seats_offered, seats_available, status, created_at, updated_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'ACTIVE', %s, %s)",
            (driver_id, vehicle["id"], *values, seats, seats, now(), now()))
        db.event(f"offer {offer_id}: published by driver {driver_id}")
        return offer_id


def own_offer(db, driver_id, offer_id):
    """Lock an offer of this driver. Somebody else's offer gives the same answer as a missing one."""
    offer = lifecycle.lock_offer(db, offer_id)
    if offer["driver_id"] != driver_id:
        raise AccessError("This ride offer does not exist.")
    return offer


@retry_when_busy
def edit_offer(driver_id, offer_id, junction_id, label, departure, seats, radius_km, detour_km):
    """Change an offer. While somebody waits for or has a seat, only the number of seats may change."""
    with transaction() as db:
        require(db, driver_id, "DRIVER", lock="UPDATE")
        offer = own_offer(db, driver_id, offer_id)
        if offer["status"] not in ("ACTIVE", "FULL"):
            raise UserError(f"This offer is already {offer['status'].lower()}.")
        if offer["departure_at"] <= now():
            raise UserError("This ride has already left.")
        vehicle = db.one("SELECT passenger_capacity FROM vehicles WHERE id = %s", (offer["vehicle_id"],))
        seats = checks.whole_number(seats, "The number of seats", 1, vehicle["passenger_capacity"])
        taken = offer["seats_offered"] - offer["seats_available"]
        if seats < taken:
            raise UserError(f"{taken} seats are already booked, so you cannot offer fewer.")
        values = check_offer(junction_id, label, departure, radius_km, detour_km)
        old = (offer["start_junction_id"], offer["start_label"], offer["departure_at"], offer["radius_m"],
               offer["detour_m"])
        if values != old and lifecycle.open_bookings(db, "offer_id", offer_id):
            raise UserError("Students have already chosen this ride. Until their bookings end, "
                            "you can only change the number of seats.")
        refuse_overlap(db, "ride_offers", "driver_id", driver_id, values[2], "('ACTIVE', 'FULL')", offer_id)
        db.run("UPDATE ride_offers SET start_junction_id = %s, start_label = %s, departure_at = %s, radius_m = %s, "
               "detour_m = %s, seats_offered = %s, seats_available = %s, status = %s, updated_at = %s WHERE id = %s",
               (*values, seats, seats - taken, "FULL" if seats == taken else "ACTIVE", now(), offer_id))


@retry_when_busy
def cancel_offer(driver_id, offer_id):
    with transaction() as db:
        require(db, driver_id, "DRIVER")
        lifecycle.cancel_offer(db, own_offer(db, driver_id, offer_id), "the driver cancelled the ride")


@retry_when_busy
def complete_offer(driver_id, offer_id):
    """After the ride: accepted bookings are completed, and requests that were never answered are closed."""
    with transaction() as db:
        require(db, driver_id, "DRIVER")
        offer = own_offer(db, driver_id, offer_id)
        if offer["status"] not in ("ACTIVE", "FULL"):
            raise UserError(f"This offer is already {offer['status'].lower()}.")
        if offer["departure_at"] > now():
            raise UserError("You can complete a ride only after its departure time.")
        for row in db.all("SELECT request_id FROM bookings WHERE offer_id = %s "
                          "AND status IN ('PENDING', 'ACCEPTED') ORDER BY request_id", (offer_id,)):
            lifecycle.lock_request(db, row["request_id"])
        for booking in lifecycle.open_bookings(db, "offer_id", offer_id):
            link = f"/student/requests/{booking['request_id']}"
            if booking["status"] == "ACCEPTED":
                lifecycle.set_booking_status(db, booking, "COMPLETED")
                lifecycle.set_request_status(db, booking["request_id"], "COMPLETED")
                notify(db, booking["student_id"], f"Your ride of {lifecycle.when(offer)} is completed.", link)
            else:
                lifecycle.set_booking_status(db, booking, "CANCELLED", "the ride left without an answer")
                notify(db, booking["student_id"], f"The ride of {lifecycle.when(offer)} left without an answer.", link)
        db.run("UPDATE ride_offers SET status = 'COMPLETED', updated_at = %s WHERE id = %s", (now(), offer_id))
        db.event(f"offer {offer_id}: now COMPLETED")


def offers_of(driver_id):
    with transaction() as db:
        return db.all(OFFER_COLUMNS + "WHERE o.driver_id = %s ORDER BY o.departure_at DESC, o.id DESC", (driver_id,))


def offer_of(driver_id, offer_id):
    """One offer of this driver, or AccessError."""
    with transaction() as db:
        offer = db.one(OFFER_COLUMNS + "WHERE o.id = %s AND o.driver_id = %s", (offer_id, driver_id))
    if offer is None:
        raise AccessError("This ride offer does not exist.")
    return offer


def matches_for_offer(driver_id, offer_id, variant="D"):
    """The ranked passengers for an offer. Each match also says whether that student has asked for a seat."""
    offer = offer_of(driver_id, offer_id)
    if offer["status"] != "ACTIVE" or offer["departure_at"] <= now():
        return []
    window = timedelta(minutes=config.TIME_WINDOW_MINUTES)
    with transaction() as db:
        requests = db.all(REQUEST_COLUMNS + "WHERE r.status = 'ACTIVE' AND a.status = 'ACTIVE' "
                          "AND r.departure_at BETWEEN %s AND %s",
                          (offer["departure_at"] - window, offer["departure_at"] + window))
        asked = {row["request_id"]: row["status"] for row in db.all(
            "SELECT request_id, status FROM bookings WHERE offer_id = %s ORDER BY id", (offer_id,))}
    matches = matching.passengers_for_offer(offer, requests, variant)
    for match in matches:
        match.booking_status = asked.get(match.student.row["id"])
    return matches


# ---- requests ----

@retry_when_busy
def create_request(student_id, junction_id, label, departure):
    """Ask for a ride to UET Gate 3. Returns the id of the request."""
    map_service.get().usable_vertex(junction_id)
    label = checks.text(label, "the pickup place", 120)
    departure = checks.departure(departure)
    with transaction() as db:
        require(db, student_id, "STUDENT", lock="UPDATE")
        refuse_overlap(db, "ride_requests", "student_id", student_id, departure, "('ACTIVE', 'BOOKED')")
        request_id = db.run(
            "INSERT INTO ride_requests (student_id, pickup_junction_id, pickup_label, departure_at, status, "
            "created_at, updated_at) VALUES (%s, %s, %s, %s, 'ACTIVE', %s, %s)",
            (student_id, junction_id, label, departure, now(), now()))
        db.event(f"request {request_id}: created by student {student_id}")
        return request_id


def check_own_request(request, student_id):
    if request is None or request["student_id"] != student_id:
        raise AccessError("This ride request does not exist.")
    return request


@retry_when_busy
def cancel_request(student_id, request_id):
    """Cancel a request with its open bookings, until the booked ride has left."""
    with transaction() as db:
        require(db, student_id, "STUDENT")
        check_own_request(db.one("SELECT * FROM ride_requests WHERE id = %s", (request_id,)), student_id)
        if db.one("SELECT b.id FROM bookings b JOIN ride_offers o ON o.id = b.offer_id WHERE b.request_id = %s "
                  "AND b.status = 'ACCEPTED' AND o.departure_at <= %s", (request_id, now())):
            raise UserError("This ride has already left.")
        lifecycle.cancel_request(db, request_id, "the student cancelled the request")


def requests_of(student_id):
    with transaction() as db:
        return db.all(REQUEST_COLUMNS + "WHERE r.student_id = %s ORDER BY r.departure_at DESC, r.id DESC",
                      (student_id,))


def request_of(student_id, request_id):
    with transaction() as db:
        return check_own_request(db.one(REQUEST_COLUMNS + "WHERE r.id = %s", (request_id,)), student_id)


def matches_for_request(student_id, request_id):
    """The ranked offers for a request. Each match also says what became of an earlier booking."""
    request = request_of(student_id, request_id)
    if request["status"] != "ACTIVE" or request["departure_at"] <= now():
        return []
    window = timedelta(minutes=config.TIME_WINDOW_MINUTES)
    with transaction() as db:
        offers = db.all(OFFER_COLUMNS + "WHERE o.status = 'ACTIVE' AND a.status = 'ACTIVE' AND o.departure_at > %s "
                        "AND o.departure_at BETWEEN %s AND %s",
                        (now(), request["departure_at"] - window, request["departure_at"] + window))
        asked = {row["offer_id"]: row["status"] for row in db.all(
            "SELECT offer_id, status FROM bookings WHERE request_id = %s ORDER BY id", (request_id,))}
    found = matching.offers_for_request(request, offers)
    for match in found:
        match.booking_status = asked.get(match.offer["id"])
    return found


# ---- bookings ----

@retry_when_busy
def book(student_id, request_id, offer_id):
    """Ask a driver for one seat. The match is calculated again here, whatever the page showed."""
    with transaction() as db:
        student = require(db, student_id, "STUDENT")
        offer = lifecycle.lock_offer(db, offer_id)
        request = check_own_request(lifecycle.lock_request(db, request_id), student_id)
        if request["status"] != "ACTIVE":
            raise UserError(f"This request is already {request['status'].lower()}.")
        if offer["status"] != "ACTIVE" or offer["departure_at"] <= now():
            raise UserError("This ride is no longer available.")
        if db.one("SELECT id FROM bookings WHERE offer_id = %s AND request_id = %s AND status = 'REJECTED'",
                  (offer_id, request_id)):
            raise UserError("The driver has already said no to this request.")
        match = matching.match_pair(offer, {**request, "email": student["email"]})
        if match is None:
            raise UserError("This ride does not fit your request.")
        try:
            booking_id = db.run(
                "INSERT INTO bookings (offer_id, request_id, student_id, status, pickup_m, to_uet_m, detour_m, "
                "created_at, updated_at) VALUES (%s, %s, %s, 'PENDING', %s, %s, %s, %s, %s)",
                (offer_id, request_id, student_id, match.pickup_metres, match.to_uet_metres, match.detour_metres,
                 now(), now()))
        except DuplicateError:
            raise UserError("You have already asked for a seat in this ride.") from None
        notify(db, offer["driver_id"], f"{student['full_name']} asks for a seat on {lifecycle.when(offer)}.",
               f"/driver/offers/{offer_id}")
        db.event(f"booking {booking_id}: student {student_id} asks for offer {offer_id}")
        return booking_id


def own_booking(db, driver_id, booking_id):
    """Lock a booking on an offer of this driver."""
    offer, request, booking = lifecycle.lock_booking(db, booking_id)
    if offer["driver_id"] != driver_id:
        raise AccessError("This booking does not exist.")
    return offer, request, booking


@retry_when_busy
def accept_booking(driver_id, booking_id):
    """Give one seat to the student.

    The offer row is locked (SELECT ... FOR UPDATE) before the seats are read. A second driver click or
    another booking for the last seat waits here, and then sees the new number of seats.
    """
    with transaction() as db:
        require(db, driver_id, "DRIVER")
        offer, request, booking = own_booking(db, driver_id, booking_id)
        if booking["status"] == "PENDING":
            if offer["status"] == "FULL" or offer["seats_available"] < 1:
                raise UserError("No seat is left in this offer.")
            if offer["status"] != "ACTIVE" or offer["departure_at"] <= now():
                raise UserError("This ride is no longer open.")
            if request["status"] != "ACTIVE":
                raise UserError("This student no longer needs the ride.")
        lifecycle.set_booking_status(db, booking, "ACCEPTED")
        lifecycle.change_seats(db, offer, -1)
        lifecycle.set_request_status(db, request["id"], "BOOKED")
        notify(db, booking["student_id"], f"Your seat for {lifecycle.when(offer)} is confirmed.",
               f"/student/requests/{request['id']}")
        for other in lifecycle.open_bookings(db, "request_id", request["id"]):
            if other["id"] != booking_id:        # these were only waiting, so no other offer loses a seat
                lifecycle.set_booking_status(db, other, "CANCELLED", "the student got a seat in another ride")


@retry_when_busy
def reject_booking(driver_id, booking_id):
    with transaction() as db:
        require(db, driver_id, "DRIVER")
        offer, request, booking = own_booking(db, driver_id, booking_id)
        lifecycle.set_booking_status(db, booking, "REJECTED")
        notify(db, booking["student_id"], f"The driver could not take you on {lifecycle.when(offer)}.",
               f"/student/requests/{request['id']}")


@retry_when_busy
def cancel_booking(account_id, role, booking_id):
    """The student or the driver of a booking cancels it before the ride leaves."""
    with transaction() as db:
        require(db, account_id, role)
        offer, request, booking = lifecycle.lock_booking(db, booking_id)
        owner = {"STUDENT": booking["student_id"], "DRIVER": offer["driver_id"]}.get(role)
        if owner != account_id:
            raise AccessError("This booking does not exist.")
        if offer["departure_at"] <= now():
            raise UserError("This ride has already left.")
        if role == "DRIVER" and booking["status"] == "PENDING":
            raise UserError("Accept or reject this booking instead.")
        by = "the student" if role == "STUDENT" else "the driver"
        lifecycle.cancel_booking(db, offer, booking, f"{by} cancelled the booking")
        if role == "STUDENT":
            notify(db, offer["driver_id"], f"A student cancelled a booking for {lifecycle.when(offer)}.",
                   f"/driver/offers/{offer['id']}")
        else:
            notify(db, booking["student_id"], f"The driver cancelled your seat for {lifecycle.when(offer)}.",
                   f"/student/requests/{request['id']}")


def bookings_of_student(student_id):
    with transaction() as db:
        return db.all(BOOKING_COLUMNS + "WHERE b.student_id = %s ORDER BY b.id DESC", (student_id,))


def bookings_of_driver(driver_id):
    with transaction() as db:
        return db.all(BOOKING_COLUMNS + "WHERE o.driver_id = %s ORDER BY b.id DESC", (driver_id,))
