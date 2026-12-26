"""Section X: people who act at the same moment, each on an own connection to MySQL."""
from datetime import timedelta

import pytest

from backend import config
from backend.services import accounts, admin, rides, vehicles
from backend.services.errors import UserError
from backend.storage.database import BusyError, transaction
from backend.tests.app.conftest import BIKE, CAR, DRIVER_HOME, PASSWORD
from backend.tests.app.test_rides import at_the_same_moment
from backend.tests.qa.reconcile import assert_consistent

ROUNDS = 5


def only_clear_errors(results):
    assert all(error is None or isinstance(error, (UserError, BusyError)) for error in results), results


def count(sql):
    with transaction() as db:
        return db.value(sql)


@pytest.mark.parametrize("vehicle", [{**CAR, "capacity": 1}, BIKE], ids=["X-001 last car seat", "X-003 motorcycle"])
def test_two_students_and_one_seat(world, vehicle):
    """Both may ask, because asking takes no seat. Both are accepted at the same moment, and one gets it."""
    for number in range(ROUNDS):
        driver = world.driver(vehicle={**vehicle, "plate": f"X-{number}"})
        offer = world.offer(driver, seats=1)
        students = [world.student() for _ in range(2)]
        requests = [world.request(student) for student in students]
        asked = at_the_same_moment([lambda s=s, r=r: rides.book(s, r, offer) for s, r in zip(students, requests)])
        assert asked == [None, None]
        bookings = [row["id"] for row in rides.bookings_of_driver(driver)]
        results = at_the_same_moment([lambda b=b: rides.accept_booking(driver, b) for b in bookings])
        assert results.count(None) == 1 and "No seat" in str([error for error in results if error][0])
        assert world.row("ride_offers", offer)["status"] == "FULL"
        assert_consistent()


@pytest.mark.parametrize("name", ["X-005 student cancels", "X-005 student cancels the request", "X-006 driver cancels the offer",
                                  "X-007 Admin suspends the student", "X-007 Admin suspends the driver", "driver rejects",
                                  "driver changes the seats", "Admin cancels the booking"])
def test_accepting_against_something_else(world, name):
    """Accept a booking while somebody else ends or changes it. Whoever wins, all rules must hold."""
    outcomes = set()
    for number in range(ROUNDS):
        driver = world.driver()
        offer = world.offer(driver, seats=2)
        student, request, booking = world.booking(driver, offer, accepted=False)
        world.booking(driver, offer)
        other = {
            "X-005 student cancels": lambda: rides.cancel_booking(student, "STUDENT", booking),
            "X-005 student cancels the request": lambda: rides.cancel_request(student, request),
            "X-006 driver cancels the offer": lambda: rides.cancel_offer(driver, offer),
            "X-007 Admin suspends the student": lambda: admin.change_status(world.admin, student, "suspend", "x"),
            "X-007 Admin suspends the driver": lambda: admin.change_status(world.admin, driver, "suspend", "x"),
            "driver rejects": lambda: rides.reject_booking(driver, booking),
            "driver changes the seats": lambda: rides.edit_offer(driver, offer, DRIVER_HOME, "Home", world.departure, 1, 4, 2),
            "Admin cancels the booking": lambda: admin.cancel_record(world.admin, "booking", booking, "x"),
        }[name]
        results = at_the_same_moment([lambda: rides.accept_booking(driver, booking), other])
        only_clear_errors(results)
        assert_consistent()
        outcomes.add(world.row("bookings", booking)["status"])
    print(name, outcomes)


def test_booking_while_the_offer_disappears(world):
    for _ in range(ROUNDS):
        driver = world.driver()
        offer = world.offer(driver)
        student = world.student()
        request = world.request(student)
        only_clear_errors(at_the_same_moment([lambda: rides.book(student, request, offer),
                                              lambda: admin.change_status(world.admin, driver, "suspend", "x")]))
        assert_consistent()


def test_x008_two_admin_windows_change_the_same_account(world):
    for _ in range(ROUNDS):
        student = world.student(approved=False)
        results = at_the_same_moment([lambda: admin.change_status(world.admin, student, "approve"),
                                      lambda: admin.change_status(world.admin, student, "reject", "x")] * 2)
        only_clear_errors(results)
        # reject and then approve is a legal order, the other way round is not
        assert (world.row("accounts", student)["status"], results.count(None)) in {("ACTIVE", 1), ("ACTIVE", 2), ("REJECTED", 1)}
        assert count("SELECT COUNT(*) AS n FROM audit_logs WHERE record_id = %d" % student) == results.count(None)


def test_concurrent_deactivation_happens_once(world):
    driver = world.driver()
    world.booking(driver, world.offer(driver))
    results = at_the_same_moment([lambda: admin.change_status(world.admin, driver, "deactivate", "x")] * 4)
    assert results.count(None) == 1
    assert_consistent()


@pytest.mark.parametrize("role", ["STUDENT", "DRIVER"])
def test_double_registration_makes_one_account(world, role):
    email = "2025cs999@student.uet.edu.pk"
    make = {"STUDENT": lambda: accounts.register_student("A", email, PASSWORD, PASSWORD),
            "DRIVER": lambda: accounts.register_driver("A", email, PASSWORD, PASSWORD, CAR)}[role]
    results = at_the_same_moment([make] * 6)
    only_clear_errors(results)
    assert results.count(None) == 1
    assert count("SELECT COUNT(*) AS n FROM accounts WHERE role <> 'ADMIN'") == 1
    assert count("SELECT COUNT(*) AS n FROM vehicles") == (role == "DRIVER")


def test_student_and_driver_registration_with_one_email(world):
    email = "2025cs999@student.uet.edu.pk"
    results = at_the_same_moment([lambda: accounts.register_student("A", email, PASSWORD, PASSWORD),
                                  lambda: accounts.register_driver("A", email, PASSWORD, PASSWORD, CAR)] * 3)
    only_clear_errors(results)
    assert results.count(None) == 1


def test_x009_double_clicks(world):
    driver = world.driver()
    results = at_the_same_moment([lambda: world.offer(driver)] * 5)
    assert results.count(None) == 1
    offer = rides.offers_of(driver)[0]["id"]
    student = world.student()
    request = world.request(student)
    assert at_the_same_moment([lambda: rides.book(student, request, offer)] * 5).count(None) == 1
    booking = rides.bookings_of_student(student)[0]["id"]
    for action in (lambda: rides.accept_booking(driver, booking), lambda: rides.cancel_booking(student, "STUDENT", booking),
                   lambda: rides.cancel_offer(driver, offer)):
        assert at_the_same_moment([action] * 5).count(None) == 1
        assert_consistent()
    results = at_the_same_moment([lambda: vehicles.replace_vehicle(driver, **BIKE)] * 5)
    only_clear_errors(results)
    assert count("SELECT COUNT(*) AS n FROM vehicles WHERE status = 'PENDING'") == 1


def test_x010_two_sessions_of_one_account(world):
    student = world.student()
    email = world.row("accounts", student)["email"]
    first, second = (accounts.login("STUDENT", email, PASSWORD) for _ in range(2))
    assert first != second
    accounts.logout(first)
    assert accounts.account_of_session(first) is None and accounts.account_of_session(second)["id"] == student


def test_many_logins_at_once(world):
    """The right password from 12 devices works 12 times, and guessing in parallel does not beat the limit."""
    email = world.row("accounts", world.student())["email"]
    wrong = at_the_same_moment([lambda n=n: accounts.login("STUDENT", email, f"wrong-pass-{n}", f"10.0.0.{n}") for n in range(20)])
    only_clear_errors(wrong)
    assert sum(str(error) == accounts.WRONG_LOGIN for error in wrong) <= config.MAX_FAILURES_PER_EMAIL
    with transaction() as db:
        db.run("DELETE FROM login_failures")
    people = [world.row("accounts", world.student())["email"] for _ in range(12)]
    good = at_the_same_moment([lambda e=e: accounts.login("STUDENT", e, PASSWORD, "10.0.0.1") for e in people])
    assert good == [None] * 12


def test_drivers_change_offers_while_students_book(world):
    """A small rush hour: 3 drivers and 6 students, every action in its own thread."""
    drivers = [world.driver(), world.driver(), world.driver(vehicle=BIKE)]
    offers = [world.offer(driver, seats=1 if driver == drivers[2] else 2) for driver in drivers]
    students = [world.student() for _ in range(6)]
    requests = [world.request(student) for student in students]
    only_clear_errors(at_the_same_moment([lambda s=s, r=r, o=o: rides.book(s, r, o)
                                          for s, r in zip(students, requests) for o in offers]))
    assert_consistent()
    actions = [lambda d=d, b=b["id"]: rides.accept_booking(d, b) for d in drivers for b in rides.bookings_of_driver(d)]
    actions += [lambda: rides.edit_offer(drivers[0], offers[0], DRIVER_HOME, "Home", world.departure, 3, 4, 2),
                lambda: rides.cancel_request(students[0], requests[0]),
                lambda: rides.create_request(students[1], 101, "Later", world.departure + timedelta(hours=2))]
    only_clear_errors(at_the_same_moment(actions))
    assert_consistent()
    assert count("SELECT COUNT(*) AS n FROM bookings WHERE status = 'ACCEPTED'") >= 4
