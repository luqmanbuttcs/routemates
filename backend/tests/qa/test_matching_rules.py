"""Section J: who fits with whom. Every combination of the rules, compared with a separate calculation."""
import itertools
from datetime import timedelta

import pytest

from backend.services import admin, matching, rides
from backend.services.errors import AccessError, UserError
from backend.storage.database import transaction
from backend.tests.app.conftest import AYESHA, BIKE, BILAL, CAR, CUT_OFF, DRIVER_HOME, HAMZA, SARA
from backend.tests.qa.reconcile import assert_consistent

# Calculated by hand from the first small map: metres to the pickup, and the detour, for a start at DRIVER_HOME.
PICKUP = {SARA: 2000, HAMZA: 3100, AYESHA: 1500, BILAL: 3500}
DETOUR = {SARA: 800, HAMZA: 1200, AYESHA: 1900, BILAL: 2900}


def change(table, record_id, **values):
    """Put a record into a state directly, also one that the services would never allow."""
    with transaction() as db:
        for column, value in values.items():
            db.run(f"UPDATE {table} SET {column} = %s WHERE id = %s", (value, record_id))


@pytest.mark.parametrize("vehicle", [CAR, BIKE], ids=["car", "motorcycle"])
def test_every_combination_of_limits_times_and_states(world, vehicle):
    """4 places x 5 times x 6 limits x 5 offer states = 600 combinations for each kind of vehicle.

    The page of the driver, the page of the student and the booking itself must all say the same.
    """
    driver = world.driver(vehicle=vehicle)
    offer = world.offer(driver, seats=1)
    student = world.student()
    request = world.request(student)
    checked = fitting = 0
    for place in PICKUP:
        limits = [(PICKUP[place], DETOUR[place]), (PICKUP[place] - 1, 9999), (30000, DETOUR[place] - 1),
                  (30000, 30000), (0, 30000), (30000, 0)]
        for minutes, (radius, detour), (status, seats, driver_status) in itertools.product(
                (0, 30, 31, -30, -31), limits,
                (("ACTIVE", 1, "ACTIVE"), ("FULL", 0, "ACTIVE"), ("CANCELLED", 1, "ACTIVE"), ("COMPLETED", 1, "ACTIVE"),
                 ("ACTIVE", 1, "SUSPENDED"))):
            with transaction() as db:
                db.run("UPDATE ride_requests SET pickup_junction_id = %s, departure_at = %s WHERE id = %s",
                       (place, world.departure + timedelta(minutes=minutes), request))
                db.run("UPDATE ride_offers SET radius_m = %s, detour_m = %s, status = %s, seats_available = %s WHERE id = %s",
                       (radius, detour, status, seats, offer))
                db.run("UPDATE accounts SET status = %s WHERE id = %s", (driver_status, driver))
            expected = (PICKUP[place] <= radius and DETOUR[place] <= detour and abs(minutes) <= 30
                        and status == "ACTIVE" and driver_status == "ACTIVE")
            for_student = rides.matches_for_request(student, request)
            assert [m.offer["id"] for m in for_student] == ([offer] if expected else []), (place, minutes, radius, detour, status)
            if driver_status == "ACTIVE":
                for_driver = rides.matches_for_offer(driver, offer)
                assert [(m.pickup_metres, m.detour_metres) for m in for_driver] == (
                    [(PICKUP[place], DETOUR[place])] if expected else [])
                if expected:
                    rides.cancel_booking(student, "STUDENT", rides.book(student, request, offer))
                else:
                    with pytest.raises(UserError):
                        rides.book(student, request, offer)
            checked += 1
            fitting += expected
    assert checked == 600 and fitting == 4 * 3 * 2


def test_j017_a_booking_for_a_suspended_driver_is_impossible(world):
    """Suspending cancels the offer in the same transaction, so nobody can book it a moment later."""
    driver = world.driver()
    offer = world.offer(driver)
    student = world.student()
    request = world.request(student)
    admin.change_status(world.admin, driver, "suspend", "x")
    with pytest.raises(UserError, match="no longer available"):
        rides.book(student, request, offer)
    assert_consistent()


def test_j018_a_suspended_student_cannot_book_and_is_not_shown(world):
    driver = world.driver()
    offer = world.offer(driver)
    student = world.student()
    request = world.request(student)
    change("accounts", student, status="SUSPENDED")
    assert rides.matches_for_offer(driver, offer) == []
    with pytest.raises(AccessError):
        rides.book(student, request, offer)


def test_j009_j010_no_road(world):
    """Junction 106 can be reached, but nobody can leave it again. Such rows can only come from an older map."""
    driver = world.driver()
    offer = world.offer(driver, radius=30, detour=30)
    student = world.student()
    request = world.request(student)
    for junction in (CUT_OFF, 555):                       # no way to UET, and not on this map at all
        change("ride_requests", request, pickup_junction_id=junction)
        assert rides.matches_for_offer(driver, offer) == [] == rides.matches_for_request(student, request)
        with pytest.raises(UserError, match="does not fit"):
            rides.book(student, request, offer)
    change("ride_requests", request, pickup_junction_id=SARA)
    for junction in (CUT_OFF, 555):
        change("ride_offers", offer, start_junction_id=junction)
        assert rides.matches_for_offer(driver, offer) == [] == rides.matches_for_request(student, request)


def test_ranking_and_equal_values(world):
    """Same place: equal detour and pickup, so the registration number decides, whatever the order of arrival."""
    driver = world.driver()
    offer = world.offer(driver)
    students = [world.student(f"Student {number}") for number in range(5)]
    for student in (students[3], students[0], students[4], students[2], students[1]):
        world.request(student)
    world.request(world.student("Best"), SARA)
    world.request(world.student("Second"), HAMZA)
    names = [m.student.row["student_name"] for m in rides.matches_for_offer(driver, offer)]
    assert names == ["Student 0", "Student 1", "Student 2", "Student 3", "Student 4", "Best", "Second"]
    for variant, _, _ in matching.VARIANTS:
        for _ in range(3):
            assert [m.student.row["student_name"] for m in rides.matches_for_offer(driver, offer, variant)] == names


def test_offers_are_ranked_by_detour_then_distance_then_number(world):
    student = world.student()
    request = world.request(student, SARA)
    offers = []
    for start in (AYESHA, DRIVER_HOME, DRIVER_HOME, SARA, HAMZA):
        driver = world.driver()
        offers.append(rides.publish_offer(driver, start, "x", world.departure, 1, 30, 30))
    found = rides.matches_for_request(student, request)
    keys = [(m.detour_metres, m.pickup_metres, m.offer["id"]) for m in found]
    assert len(found) == 5 and keys == sorted(keys)
    assert found[0].offer["id"] == offers[3] and found[0].detour_metres == 0        # the driver starts at the student


def test_matching_lab_and_booking_agree(world):
    driver = world.driver()
    offer = world.offer(driver)
    for place in PICKUP:
        world.request(world.student(), place)
    _, how_many, results = admin.compare_variants(world.admin, offer)
    assert how_many == 4 and [row["variant"] for row in results] == ["A", "B", "C0", "C1", "C2", "D"]
    assert all(row["same"] and len(row["matches"]) == 3 for row in results)
    with pytest.raises(UserError, match="does not exist"):
        admin.compare_variants(world.admin, 999999)
