"""Offers, requests, matching, bookings, seats and people who act at the same moment, with real MySQL."""
import threading
from datetime import timedelta

import pytest

from backend.clock import now
from backend.services import accounts, admin, matching, notifications, rides
from backend.services.errors import AccessError, UserError
from backend.storage.database import transaction
from backend.tests.app.conftest import (AYESHA, BIKE, BILAL, CUT_OFF, DRIVER_HOME, HAMZA, PASSWORD, SARA, UET)


def seats(world, offer_id):
    row = world.row("ride_offers", offer_id)
    return row["seats_available"], row["status"]


# ---- offers and requests ----

@pytest.mark.parametrize("change, message", [
    ({"seats": 4}, "from 1 to 3"), ({"seats": 0}, "from 1 to 3"), ({"radius": -1}, "R, the pickup"),
    ({"radius": "nan"}, "R, the pickup"), ({"detour": 31}, "L, the extra"), ({"detour": None}, "L, the extra")])
def test_wrong_offer(world, change, message):
    with pytest.raises(UserError, match=message):
        world.offer(world.driver(), **change)


def test_wrong_times_and_places(world):
    driver, student = world.driver(), world.student()
    for departure in (now() - timedelta(minutes=1), now() + timedelta(days=31), None, "tomorrow"):
        with pytest.raises(UserError):
            rides.publish_offer(driver, DRIVER_HOME, "Home", departure, 1, 4, 2)
        with pytest.raises(UserError):
            rides.create_request(student, SARA, "Pickup", departure)
    for junction in (CUT_OFF, UET, 999, None, "101"):
        with pytest.raises(UserError):
            world.request(student, junction)


def test_trips_of_one_person_may_not_overlap(world):
    driver, student = world.driver(), world.student()
    world.offer(driver)
    world.request(student)
    soon = world.departure + timedelta(minutes=59)
    with pytest.raises(UserError, match="already have a trip"):
        world.offer(driver, departure=soon)
    with pytest.raises(UserError, match="already have a trip"):
        world.request(student, departure=soon)
    assert world.request(student, departure=world.departure + timedelta(minutes=60))


# ---- matching ----

def test_matches_are_the_hand_calculated_ones(world):
    """Case D1 of Phase 6: with R = 4 km and L = 2 km Sara, Hamza and Ayesha fit, and Bilal does not."""
    driver = world.driver()
    offer = world.offer(driver)
    for name, junction in [("Bilal", BILAL), ("Ayesha", AYESHA), ("Hamza", HAMZA), ("Sara", SARA)]:
        world.request(world.student(name), junction)
    for variant, _, _ in matching.VARIANTS:
        found = rides.matches_for_offer(driver, offer, variant)
        assert [(m.student.row["student_name"], m.pickup_metres, m.detour_metres) for m in found] == [
            ("Sara", 2000, 800), ("Hamza", 3100, 1200), ("Ayesha", 1500, 1900)], variant


def test_time_window_is_checked_apart_from_the_roads(world):
    driver = world.driver()
    offer = world.offer(driver)
    inside = world.request(world.student(), departure=world.departure + timedelta(minutes=30))
    world.request(world.student(), departure=world.departure + timedelta(minutes=31))
    assert [m.student.row["id"] for m in rides.matches_for_offer(driver, offer)] == [inside]


def test_student_sees_the_best_offer_first(world):
    near, far, closed = world.driver("Near"), world.driver("Far"), world.driver("Closed")
    rides.publish_offer(near, HAMZA, "Near", world.departure, 1, 10, 10)
    world.offer(far)
    rides.cancel_offer(closed, world.offer(closed))
    student = world.student()
    request = world.request(student)
    found = rides.matches_for_request(student, request)
    assert [m.offer["driver_name"] for m in found] == ["Far", "Near"]     # detours 800 m and 5800 m
    assert (found[0].detour_metres, found[1].detour_metres) == (800, 5800)


# ---- bookings ----

def test_book_accept_complete(world):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer, accepted=False)
    assert seats(world, offer) == (3, "ACTIVE")                          # asking does not take a seat yet
    rides.accept_booking(driver, booking)
    assert seats(world, offer) == (2, "ACTIVE")
    assert world.row("ride_requests", request)["status"] == "BOOKED"
    with pytest.raises(UserError, match="after its departure"):
        rides.complete_offer(driver, offer)
    world.leave(offer)
    rides.complete_offer(driver, offer)
    assert world.row("bookings", booking)["status"] == "COMPLETED"
    assert world.row("ride_requests", request)["status"] == "COMPLETED"
    assert world.row("ride_offers", offer)["status"] == "COMPLETED"
    assert notifications.unread_count(student) == 3                      # approved, accepted, completed


def test_motorcycle_takes_exactly_one_passenger(world):
    driver = world.driver(vehicle=BIKE)
    with pytest.raises(UserError, match="from 1 to 1"):
        world.offer(driver, seats=2)
    offer = world.offer(driver, seats=1)
    _, _, second = world.booking(driver, offer, accepted=False)
    first_student, _, first = world.booking(driver, offer)
    assert seats(world, offer) == (0, "FULL")
    with pytest.raises(UserError, match="No seat"):
        rides.accept_booking(driver, second)
    late = world.student()
    with pytest.raises(UserError, match="no longer available"):
        rides.book(late, world.request(late), offer)
    rides.cancel_booking(first_student, "STUDENT", first)
    assert seats(world, offer) == (1, "ACTIVE")
    rides.accept_booking(driver, second)
    assert seats(world, offer) == (0, "FULL")


def test_same_seat_cannot_be_booked_twice_by_one_student(world):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer, accepted=False)
    with pytest.raises(UserError, match="already asked"):
        rides.book(student, request, offer)
    rides.cancel_booking(student, "STUDENT", booking)
    assert rides.book(student, request, offer)                           # after cancelling it is allowed again


def test_reject(world):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer, accepted=False)
    rides.reject_booking(driver, booking)
    assert seats(world, offer) == (3, "ACTIVE") and world.row("bookings", booking)["status"] == "REJECTED"
    with pytest.raises(UserError, match="already said no"):
        rides.book(student, request, offer)
    for action in (rides.accept_booking, rides.reject_booking):
        with pytest.raises(UserError, match="already rejected"):
            action(driver, booking)


def test_accepting_twice_takes_one_seat(world):
    driver = world.driver()
    offer = world.offer(driver)
    _, _, booking = world.booking(driver, offer)
    with pytest.raises(UserError, match="already accepted"):
        rides.accept_booking(driver, booking)
    assert seats(world, offer) == (2, "ACTIVE")


def test_booking_that_does_not_fit_is_refused(world):
    offer = world.offer(world.driver())
    student = world.student()
    with pytest.raises(UserError, match="does not fit"):                 # Bilal's detour is 2900 m, L is 2000 m
        rides.book(student, world.request(student, BILAL), offer)


def test_first_accepted_seat_cancels_the_other_questions(world):
    drivers = [world.driver(), world.driver()]
    offers = [world.offer(driver) for driver in drivers]
    student = world.student()
    request = world.request(student)
    bookings = [rides.book(student, request, offer) for offer in offers]
    rides.accept_booking(drivers[0], bookings[0])
    assert world.row("bookings", bookings[1])["status"] == "CANCELLED"
    with pytest.raises(UserError):
        rides.accept_booking(drivers[1], bookings[1])
    assert seats(world, offers[1]) == (3, "ACTIVE")


def test_cancelled_offer_frees_its_students(world):
    driver = world.driver()
    offer = world.offer(driver)
    accepted = world.booking(driver, offer)
    waiting = world.booking(driver, offer, accepted=False, junction=HAMZA)
    rides.cancel_offer(driver, offer)
    for _, request, booking in (accepted, waiting):
        assert world.row("bookings", booking)["status"] == "CANCELLED"
        assert world.row("ride_requests", request)["status"] == "ACTIVE"
    assert seats(world, offer) == (3, "CANCELLED")
    with pytest.raises(UserError, match="already cancelled"):
        rides.cancel_offer(driver, offer)


def test_cancelled_request_gives_the_seat_back(world):
    driver = world.driver()
    offer = world.offer(driver, seats=1)
    student, request, booking = world.booking(driver, offer)
    assert seats(world, offer) == (0, "FULL")
    rides.cancel_request(student, request)
    assert seats(world, offer) == (1, "ACTIVE")
    assert world.row("bookings", booking)["status"] == "CANCELLED"


def test_edit_offer_never_breaks_a_booking(world):
    driver = world.driver()
    offer = world.offer(driver)
    rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 3, 5, 3)
    world.booking(driver, offer)
    world.booking(driver, offer, junction=HAMZA)
    with pytest.raises(UserError, match="only change the number of seats"):
        rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 3, 1, 3)
    with pytest.raises(UserError, match="already booked"):
        rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 1, 5, 3)
    rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 2, 5, 3)
    assert seats(world, offer) == (0, "FULL")


def test_nothing_can_be_cancelled_after_the_ride_left(world):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer)
    world.leave(offer)
    for action in (lambda: rides.cancel_booking(student, "STUDENT", booking),
                   lambda: rides.cancel_booking(driver, "DRIVER", booking),
                   lambda: rides.cancel_request(student, request)):
        with pytest.raises(UserError, match="already left"):
            action()


# ---- other people's records ----

def test_nobody_can_touch_records_of_others(world):
    driver, other_driver = world.driver(), world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer, accepted=False)
    other_student = world.student()
    attempts = [
        lambda: rides.accept_booking(other_driver, booking), lambda: rides.reject_booking(other_driver, booking),
        lambda: rides.cancel_offer(other_driver, offer), lambda: rides.complete_offer(other_driver, offer),
        lambda: rides.edit_offer(other_driver, offer, DRIVER_HOME, "x", world.departure, 1, 1, 1),
        lambda: rides.offer_of(other_driver, offer), lambda: rides.matches_for_offer(other_driver, offer),
        lambda: rides.cancel_booking(other_driver, "DRIVER", booking),
        lambda: rides.cancel_booking(other_student, "STUDENT", booking),
        lambda: rides.cancel_request(other_student, request), lambda: rides.request_of(other_student, request),
        lambda: rides.book(other_student, request, offer), lambda: rides.matches_for_request(other_student, request),
        # the right person, but in the wrong role
        lambda: rides.accept_booking(student, booking), lambda: rides.book(driver, request, offer),
        lambda: world.offer(student), lambda: world.request(driver),
        lambda: rides.cancel_booking(student, "DRIVER", booking),
        lambda: rides.accept_booking(world.admin, booking),
    ]
    for number, attempt in enumerate(attempts):
        with pytest.raises(AccessError):
            attempt()
            pytest.fail(f"attempt {number} was allowed")
    assert world.row("bookings", booking)["status"] == "PENDING"
    assert seats(world, offer) == (3, "ACTIVE")


# ---- at the same moment ----

def at_the_same_moment(actions):
    """Start every action together in its own thread. Returns the errors, None for a success."""
    barrier = threading.Barrier(len(actions))
    results = [None] * len(actions)

    def run(number, action):
        barrier.wait()
        try:
            action()
        except Exception as error:
            results[number] = error
    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(actions)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


@pytest.mark.parametrize("round_number", range(3))
def test_many_students_and_the_last_seats(world, round_number):
    """Eight bookings are accepted at the same moment, but only two seats exist."""
    driver = world.driver()
    offer = world.offer(driver, seats=2)
    bookings = [world.booking(driver, offer, accepted=False)[2] for _ in range(8)]
    results = at_the_same_moment([lambda booking=booking: rides.accept_booking(driver, booking)
                                  for booking in bookings])
    assert results.count(None) == 2
    assert all(isinstance(error, UserError) for error in results if error is not None)
    assert seats(world, offer) == (0, "FULL")
    with transaction() as db:
        assert db.value("SELECT COUNT(*) AS n FROM bookings WHERE status = 'ACCEPTED'") == 2


def test_double_click_books_once(world):
    offer = world.offer(world.driver())
    student = world.student()
    request = world.request(student)
    results = at_the_same_moment([lambda: rides.book(student, request, offer)] * 5)
    assert results.count(None) == 1
    results = at_the_same_moment([lambda: world.request(student, departure=world.departure + timedelta(hours=3))] * 5)
    assert results.count(None) == 1


def test_two_drivers_accept_the_same_student(world):
    drivers = [world.driver() for _ in range(4)]
    offers = [world.offer(driver) for driver in drivers]
    student = world.student()
    request = world.request(student)
    bookings = [rides.book(student, request, offer) for offer in offers]
    results = at_the_same_moment([lambda pair=pair: rides.accept_booking(*pair) for pair in zip(drivers, bookings)])
    assert results.count(None) == 1
    assert sorted(seats(world, offer)[0] for offer in offers) == [2, 3, 3, 3]


def test_accept_cancel_and_suspend_together_keep_the_seats_right(world):
    """Whatever wins, seats_available must equal the offered seats minus the accepted bookings."""
    driver = world.driver()
    offer = world.offer(driver, seats=3)
    people = [world.booking(driver, offer, accepted=number < 2) for number in range(5)]
    actions = [lambda b=booking: rides.accept_booking(driver, b) for _, _, booking in people[2:]]
    actions += [lambda s=student, b=booking: rides.cancel_booking(s, "STUDENT", b) for student, _, booking in people[:2]]
    actions += [lambda: admin.change_status(world.admin, people[0][0], "suspend", "Test"),
                lambda: rides.cancel_request(people[2][0], people[2][1])]
    results = at_the_same_moment(actions)
    assert all(error is None or isinstance(error, UserError) for error in results), results
    with transaction() as db:
        accepted = db.value("SELECT COUNT(*) AS n FROM bookings WHERE status = 'ACCEPTED'")
    left, status = seats(world, offer)
    assert left == 3 - accepted and status == ("FULL" if left == 0 else "ACTIVE")


def test_sql_in_text_stays_text(world):
    evil = "x'); DROP TABLE bookings; --"
    student = accounts.register_student(evil, world.email(), PASSWORD, PASSWORD)
    assert world.row("accounts", student)["full_name"] == evil
    assert admin.list_accounts(world.admin, "STUDENT", search="' OR 1=1 --") == []
    assert len(admin.list_accounts(world.admin, "STUDENT", search="DROP TABLE")) == 1
