"""Sections H, I, M and N: every state of a booking, an offer and a request with every action."""
import random
from datetime import timedelta

import pytest

from backend.services import admin, lifecycle, rides, vehicles
from backend.services.errors import UserError
from backend.storage.database import StorageError, transaction
from backend.tests.app.conftest import BIKE, BILAL, DRIVER_HOME, HAMZA, SARA
from backend.tests.qa.reconcile import assert_consistent


def state(world, ids):
    """(booking, request, offer, free seats)"""
    offer = world.row("ride_offers", ids["offer"])
    return (world.row("bookings", ids["booking"])["status"], world.row("ride_requests", ids["request"])["status"],
            offer["status"], offer["seats_available"])


def make(world, status, seats=2):
    """A booking in this state, reached only with real actions."""
    driver = world.driver()
    offer = world.offer(driver, seats=seats)
    student, request, booking = world.booking(driver, offer, accepted=status in ("ACCEPTED", "COMPLETED"))
    if status == "REJECTED":
        rides.reject_booking(driver, booking)
    elif status == "CANCELLED":
        rides.cancel_booking(student, "STUDENT", booking)
    elif status == "COMPLETED":
        world.leave(offer)
        rides.complete_offer(driver, offer)
    return {"driver": driver, "offer": offer, "student": student, "request": request, "booking": booking}


ACTIONS = {
    "driver accepts": lambda w, i: rides.accept_booking(i["driver"], i["booking"]),
    "driver rejects": lambda w, i: rides.reject_booking(i["driver"], i["booking"]),
    "student cancels the booking": lambda w, i: rides.cancel_booking(i["student"], "STUDENT", i["booking"]),
    "driver cancels the booking": lambda w, i: rides.cancel_booking(i["driver"], "DRIVER", i["booking"]),
    "Admin cancels the booking": lambda w, i: admin.cancel_record(w.admin, "booking", i["booking"], "x"),
    "student cancels the request": lambda w, i: rides.cancel_request(i["student"], i["request"]),
    "Admin cancels the request": lambda w, i: admin.cancel_record(w.admin, "request", i["request"], "x"),
    "driver cancels the offer": lambda w, i: rides.cancel_offer(i["driver"], i["offer"]),
    "Admin cancels the offer": lambda w, i: admin.cancel_record(w.admin, "offer", i["offer"], "x"),
    "driver completes the ride": lambda w, i: (w.leave(i["offer"]), rides.complete_offer(i["driver"], i["offer"])),
    "Admin suspends the student": lambda w, i: admin.change_status(w.admin, i["student"], "suspend", "x"),
    "Admin suspends the driver": lambda w, i: admin.change_status(w.admin, i["driver"], "suspend", "x"),
}
CANCEL_REQUEST = {"PENDING": ("CANCELLED", "CANCELLED", "ACTIVE", 2), "ACCEPTED": ("CANCELLED", "CANCELLED", "ACTIVE", 2),
                  "REJECTED": ("REJECTED", "CANCELLED", "ACTIVE", 2), "CANCELLED": ("CANCELLED", "CANCELLED", "ACTIVE", 2)}
CANCEL_OFFER = {"PENDING": ("CANCELLED", "ACTIVE", "CANCELLED", 2), "ACCEPTED": ("CANCELLED", "ACTIVE", "CANCELLED", 2),
                "REJECTED": ("REJECTED", "ACTIVE", "CANCELLED", 2), "CANCELLED": ("CANCELLED", "ACTIVE", "CANCELLED", 2)}
CANCEL_BOOKING = {"PENDING": ("CANCELLED", "ACTIVE", "ACTIVE", 2), "ACCEPTED": ("CANCELLED", "ACTIVE", "ACTIVE", 2)}
# action -> state before -> (booking, request, offer, free seats) after. What is missing here must be refused.
EXPECTED = {
    "driver accepts": {"PENDING": ("ACCEPTED", "BOOKED", "ACTIVE", 1)},
    "driver rejects": {"PENDING": ("REJECTED", "ACTIVE", "ACTIVE", 2)},
    "student cancels the booking": CANCEL_BOOKING,
    "driver cancels the booking": {"ACCEPTED": CANCEL_BOOKING["ACCEPTED"]},      # a pending one is rejected instead
    "Admin cancels the booking": CANCEL_BOOKING,
    "student cancels the request": CANCEL_REQUEST, "Admin cancels the request": CANCEL_REQUEST,
    "driver cancels the offer": CANCEL_OFFER, "Admin cancels the offer": CANCEL_OFFER,
    "driver completes the ride": {
        "PENDING": ("CANCELLED", "ACTIVE", "COMPLETED", 2), "ACCEPTED": ("COMPLETED", "COMPLETED", "COMPLETED", 1),
        "REJECTED": ("REJECTED", "ACTIVE", "COMPLETED", 2), "CANCELLED": ("CANCELLED", "ACTIVE", "COMPLETED", 2)},
    "Admin suspends the student": {**CANCEL_REQUEST, "COMPLETED": ("COMPLETED", "COMPLETED", "COMPLETED", 1)},
    "Admin suspends the driver": {**CANCEL_OFFER, "COMPLETED": ("COMPLETED", "COMPLETED", "COMPLETED", 1)},
}


@pytest.mark.parametrize("before", ["PENDING", "ACCEPTED", "REJECTED", "CANCELLED", "COMPLETED"])
@pytest.mark.parametrize("action", ACTIONS)
def test_every_booking_state_with_every_action(world, before, action):
    """5 states x 12 actions = 60 pairs, with the state of all three records and the seats."""
    ids = make(world, before)
    old = state(world, ids)
    assert old[0] == before
    if before in EXPECTED[action]:
        ACTIONS[action](world, ids)
        assert state(world, ids) == EXPECTED[action][before]
    else:
        with pytest.raises(UserError):
            ACTIONS[action](world, ids)
        assert state(world, ids) == old
    assert_consistent()


def test_steps_in_the_code_are_the_documented_ones():
    assert lifecycle.BOOKING_STEPS == {
        "PENDING": ("ACCEPTED", "REJECTED", "CANCELLED"), "ACCEPTED": ("CANCELLED", "COMPLETED"),
        "REJECTED": (), "CANCELLED": (), "COMPLETED": ()}
    with pytest.raises(ValueError):
        lifecycle.open_bookings(None, "id; DROP TABLE bookings", 1)


# ---- offers ----

def offer_in(world, status):
    driver = world.driver()
    offer = world.offer(driver, seats=1)
    if status == "FULL":
        world.booking(driver, offer)
    elif status == "CANCELLED":
        rides.cancel_offer(driver, offer)
    elif status == "COMPLETED":
        world.leave(offer)
        rides.complete_offer(driver, offer)
    return driver, offer


@pytest.mark.parametrize("status", ["ACTIVE", "FULL", "CANCELLED", "COMPLETED"])
def test_i008_to_i017_every_offer_state(world, status):
    """Edit, book, complete before the ride left, and cancel, for an offer in each state."""
    driver, offer = offer_in(world, status)
    late = world.student()
    request = world.request(late)
    before = world.row("ride_offers", offer)
    if status == "ACTIVE":
        rides.edit_offer(driver, offer, HAMZA, "Hamza's street", world.departure, 2, 5, 5)
        changed = world.row("ride_offers", offer)
        assert (changed["start_junction_id"], changed["seats_offered"], changed["seats_available"], changed["radius_m"]) \
            == (HAMZA, 2, 2, 5000)
        rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 1, 4, 2)
        assert rides.book(late, request, offer)
    else:
        with pytest.raises(UserError, match="no longer available"):
            rides.book(late, request, offer)
        with pytest.raises(UserError):
            rides.edit_offer(driver, offer, HAMZA, "Hamza's street", world.departure, 1, 5, 5)
        assert world.row("ride_offers", offer) == before
        assert rides.matches_for_offer(driver, offer) == []
        assert offer not in [match.offer["id"] for match in rides.matches_for_request(late, request)]
    if status in ("ACTIVE", "FULL"):
        with pytest.raises(UserError, match="only after its departure"):
            rides.complete_offer(driver, offer)
        rides.cancel_offer(driver, offer)
        assert world.row("ride_offers", offer)["status"] == "CANCELLED"
    else:
        for action in (rides.complete_offer, rides.cancel_offer):
            with pytest.raises(UserError, match=f"already {status.lower()}"):
                action(driver, offer)
    assert_consistent()


def test_f032_f033_edit_with_waiting_and_confirmed_passengers(world):
    for accepted in (False, True):
        driver = world.driver()
        offer = world.offer(driver, seats=2)
        world.booking(driver, offer, accepted=accepted)
        for change in [(HAMZA, "Home", world.departure, 2, 4, 2), (DRIVER_HOME, "Other", world.departure, 2, 4, 2),
                       (DRIVER_HOME, "Home", world.departure + timedelta(minutes=1), 2, 4, 2),
                       (DRIVER_HOME, "Home", world.departure, 2, 5, 2), (DRIVER_HOME, "Home", world.departure, 2, 4, 3)]:
            with pytest.raises(UserError, match="only change the number of seats"):
                rides.edit_offer(driver, offer, *change)
        rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 3, 4, 2)
        assert world.row("ride_offers", offer)["seats_available"] == (2 if accepted else 3)
    assert_consistent()


def test_t_edit_after_departure_is_refused(world):
    driver = world.driver()
    offer = world.offer(driver)
    world.leave(offer)
    with pytest.raises(UserError, match="already left"):
        rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 1, 4, 2)


# ---- seats ----

@pytest.mark.parametrize("capacity", [1, 2, 3, 7])
def test_n001_to_n008_seats_from_empty_to_full_and_back(world, capacity):
    vehicle = {"category": "CAR", "make": "Suzuki", "model": "Bolan", "color": "White", "plate": "VAN-1", "capacity": capacity}
    driver = world.driver(vehicle=vehicle)
    offer = world.offer(driver, seats=capacity)
    people = [world.booking(driver, offer, accepted=False) for _ in range(capacity + 1)]
    assert world.row("ride_offers", offer)["seats_available"] == capacity          # N-008: waiting takes no seat
    for number, (_, _, booking) in enumerate(people[:capacity], 1):
        rides.accept_booking(driver, booking)
        row = world.row("ride_offers", offer)
        assert (row["seats_available"], row["status"]) == (capacity - number, "FULL" if number == capacity else "ACTIVE")
    with pytest.raises(UserError, match="No seat is left"):                        # N-005
        rides.accept_booking(driver, people[-1][2])
    student, _, booking = people[0]
    rides.cancel_booking(student, "STUDENT", booking)                             # N-006
    rides.accept_booking(driver, people[-1][2])
    assert world.row("ride_offers", offer)["status"] == "FULL"
    assert_consistent()


@pytest.mark.parametrize("capacity", [1, 3, 7])
def test_g011_g012_g013_offered_seats_and_capacity(world, capacity):
    driver = world.driver(vehicle={"category": "CAR", "make": "a", "model": "b", "color": "c", "plate": "P-1",
                                   "capacity": capacity})
    for seats in (0, -1, capacity + 1, 1.5, None, "", "x", float("nan"), float("inf"), 10 ** 400):
        with pytest.raises(UserError, match=f"from 1 to {capacity}"):
            world.offer(driver, seats=seats)
    for seats in {1, capacity}:
        offer = world.offer(driver, seats=seats)
        assert world.row("ride_offers", offer)["seats_offered"] == seats
        rides.cancel_offer(driver, offer)


def test_g024_g026_motorcycle_limit_holds_in_the_service_and_in_mysql(world):
    driver = world.driver(vehicle=BIKE)
    for seats in (0, 2, 3, 7):
        with pytest.raises(UserError, match="from 1 to 1"):
            world.offer(driver, seats=seats)
    offer = world.offer(driver, seats=1)
    with pytest.raises(UserError):
        rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 2, 4, 2)
    with pytest.raises(StorageError), transaction() as db:
        db.run("UPDATE vehicles SET passenger_capacity = 2 WHERE driver_id = %s", (driver,))
    assert_consistent()


def test_g014_to_g016_g033_replace_the_vehicle(world):
    driver = world.driver()
    first = vehicles.current_vehicle(driver)["id"]
    offer = world.offer(driver)
    world.booking(driver, offer)
    with pytest.raises(UserError, match="open ride offers"):
        vehicles.replace_vehicle(driver, **BIKE)
    assert vehicles.current_vehicle(driver)["id"] == first
    rides.cancel_offer(driver, offer)
    second = vehicles.replace_vehicle(driver, **BIKE)
    assert world.row("vehicles", first)["status"] == "RETIRED" and world.row("ride_offers", offer)["vehicle_id"] == first
    third = vehicles.replace_vehicle(driver, **{**BIKE, "color": "Blue"})        # the same plate again
    assert [row["id"] for row in vehicles.vehicles_of(driver)] == [third, second, first]
    admin.decide_vehicle(world.admin, third, False, "Wrong papers")
    assert vehicles.current_vehicle(driver) is None
    for approve in (True, False):
        with pytest.raises(UserError, match="not waiting"):
            admin.decide_vehicle(world.admin, third, approve, "x")
    assert_consistent()


# ---- requests ----

def test_h_request_from_creation_to_the_end(world):
    student = world.student()
    request = world.request(student)
    row = rides.request_of(student, request)
    assert (row["pickup_junction_id"], row["pickup_label"], row["departure_at"], row["status"]) == (
        SARA, "Pickup", world.departure, "ACTIVE")
    assert rides.matches_for_request(student, request) == []                     # H-011: no driver yet
    first = world.driver()
    offer = world.offer(first)
    assert len(rides.matches_for_request(student, request)) == 1                 # H-012
    second = world.driver()
    world.offer(second)
    assert len(rides.matches_for_request(student, request)) == 2                 # H-013
    rides.cancel_offer(first, offer)
    admin.change_status(world.admin, second, "suspend", "x")                     # H-015, H-017
    assert rides.matches_for_request(student, request) == []
    rides.cancel_request(student, request)
    with pytest.raises(UserError, match="already cancelled"):
        rides.cancel_request(student, request)
    assert rides.matches_for_request(student, request) == []


def test_h014_h018_full_offer_and_suspended_student_disappear(world):
    driver = world.driver()
    offer = world.offer(driver, seats=1)
    waiting = world.student()
    request = world.request(waiting)
    world.booking(driver, offer)
    assert rides.matches_for_request(waiting, request) == []
    other = world.driver()
    free = world.offer(other)
    assert len(rides.matches_for_offer(other, free)) == 1
    admin.change_status(world.admin, waiting, "suspend", "x")
    assert rides.matches_for_offer(other, free) == []


# ---- long random sequences ----

@pytest.mark.parametrize("seed", [0, 1, 5, 6, 7, 8, 9])
def test_random_sequences_keep_every_rule(world, seed):
    """120 random actions by 4 students, 3 drivers and the Admin. Refusals are fine, broken rules are not.

    Repeat one case with: pytest "backend/tests/qa/test_lifecycles.py::test_random_sequences_keep_every_rule[5]"
    """
    dice = random.Random(seed)
    students = [world.student() for _ in range(4)]
    drivers = [world.driver(), world.driver(), world.driver(vehicle=BIKE)]
    everyone = students + drivers
    legal = {(old, new) for old, steps in lifecycle.BOOKING_STEPS.items() for new in steps}

    def pick(table, owner):
        """(owner, id) of a random record. One time in ten somebody else tries, which has to be refused."""
        with transaction() as db:
            rows = db.all(f"SELECT * FROM {table} ORDER BY id")
        if not rows:
            return dice.choice(everyone), 0
        still_open = [row for row in rows if row["status"] in ("PENDING", "ACTIVE", "ACCEPTED", "BOOKED", "FULL")]
        row = dice.choice(still_open if still_open and dice.random() < 0.9 else rows)
        return (dice.choice(everyone) if dice.random() < 0.1 else row[owner]), row["id"]

    def pick_booking():
        """(student, driver, id)"""
        student, booking = pick("bookings", "student_id")
        row = world.row("bookings", booking) if booking else None
        return student, world.row("ride_offers", row["offer_id"])["driver_id"] if row else 0, booking

    def book():
        student, request = pick("ride_requests", "student_id")
        with transaction() as db:
            fitting = db.all("SELECT o.id FROM ride_offers o JOIN ride_requests r ON r.id = %s "
                             "AND ABS(TIMESTAMPDIFF(MINUTE, o.departure_at, r.departure_at)) <= 40 ORDER BY o.id", (request,))
        rides.book(student, request, dice.choice(fitting)["id"] if fitting else 0)

    def edit():
        driver, offer = pick("ride_offers", "driver_id")
        rides.edit_offer(driver, offer, DRIVER_HOME, "H", time(), dice.choice([1, 2, 3]), 4, dice.choice([1, 3]))

    def complete():
        driver, offer = pick("ride_offers", "driver_id")
        world.leave(offer)
        rides.complete_offer(driver, offer)

    def statuses():
        with transaction() as db:
            return {row["id"]: row["status"] for row in db.all("SELECT id, status FROM bookings")}

    def time():
        return world.departure + timedelta(hours=dice.randrange(0, 48, 2), minutes=dice.choice([0, 0, 10, 30]))

    def reactivate():
        with transaction() as db:
            closed = db.all("SELECT id FROM accounts WHERE status = 'SUSPENDED' ORDER BY id")
        admin.change_status(world.admin, dice.choice(closed)["id"] if closed else 0, "reactivate", "x")

    def request():
        rides.create_request(dice.choice(students), dice.choice([SARA, HAMZA, BILAL]), "P", time())

    def offer():
        rides.publish_offer(dice.choice(drivers), DRIVER_HOME, "H", time(), dice.choice([1, 1, 2, 3]), 4, dice.choice([1, 3]))

    def common_ride():
        """An offer and two requests for the same hour, so that bookings are likely."""
        departure = time()
        rides.publish_offer(dice.choice(drivers), DRIVER_HOME, "H", departure, 1, 4, 3)
        for student in dice.sample(students, 2):
            rides.create_request(student, SARA, "P", departure)

    actions = [
        (request, 3), (offer, 3), (common_ride, 6), (book, 30),
        (lambda: rides.accept_booking(*pick_booking()[1:]), 18),
        (lambda: rides.reject_booking(*pick_booking()[1:]), 3),
        (lambda: (lambda student, _, booking: rides.cancel_booking(student, "STUDENT", booking))(*pick_booking()), 4),
        (lambda: (lambda _, driver, booking: rides.cancel_booking(driver, "DRIVER", booking))(*pick_booking()), 3),
        (lambda: rides.cancel_request(*pick("ride_requests", "student_id")), 3),
        (lambda: rides.cancel_offer(*pick("ride_offers", "driver_id")), 2), (edit, 3), (complete, 2),
        (lambda: admin.change_status(world.admin, dice.choice(everyone), "suspend", "x"), 1), (reactivate, 4),
        (lambda: admin.cancel_record(world.admin, "booking", pick("bookings", "student_id")[1], "x"), 2),
        (lambda: vehicles.replace_vehicle(dice.choice(drivers), **{**BIKE, "plate": f"NEW-{dice.randrange(9)}"}), 1),
    ]
    done = 0
    for step in range(120):
        action = dice.choices([a for a, _ in actions], [w for _, w in actions])[0]
        before = statuses()
        try:
            action()
            done += 1
        except UserError:
            pass
        after = statuses()
        for booking, status in before.items():
            assert after[booking] == status or (status, after[booking]) in legal, (seed, step)
        assert_consistent()
    print(f"seed {seed}: {done} of 120 actions were allowed, bookings: {statuses()}")
    assert done >= 30 and len(statuses()) >= 5
