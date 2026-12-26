"""Sections T and V: every value that a person can send, with borders, wrong types and random rubbish.

The rule for all of them: a clean value, or a UserError that the page can show. Never another exception.
"""
from datetime import datetime, timedelta, timezone

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

from backend import clock, config
from backend.clock import now
from backend.services import accounts, admin, checks, map_service, matching, rides
from backend.services.errors import UserError
from backend.tests.app.conftest import CAR, DRIVER_HOME, PASSWORD, SARA
from backend.tests.qa.reconcile import assert_consistent

FUZZ = settings(derandomize=True, deadline=None, max_examples=400, suppress_health_check=[HealthCheck.function_scoped_fixture])
any_text = st.text(st.characters(), max_size=300)                      # also letters that UTF-8 cannot write
rubbish = st.one_of(st.none(), st.booleans(), st.integers(), st.floats(), any_text, st.binary(max_size=20),
                    st.lists(st.integers(), max_size=3), st.dictionaries(any_text, st.integers(), max_size=2), st.just(10 ** 400),
                    st.datetimes(), st.just("9" * 5000))


# ---- texts and numbers ----

@pytest.mark.parametrize("value, expected", [
    ("  a   b ", "a b"), ("a\nb\tc", "a b c"), ("سارہ خان", "سارہ خان"), ("😀", "😀"), ("O'Brien-Smith", "O'Brien-Smith"),
    ("a" * 100, "a" * 100), (12, "12")])
def test_text_is_cleaned(value, expected):
    assert checks.text(value, "a name", 100) == expected


@pytest.mark.parametrize("value", ["", "   ", "\t\n", None, "a" * 101, "a\0b", "a\x07", "\u202eevil", "a\u200bb", "\ud800", False, 0, []])
def test_text_is_refused(value):
    with pytest.raises(UserError):
        checks.text(value, "a name", 100)


@pytest.mark.parametrize("value, expected", [(1, 1), (7, 7), ("3", 3), (3.0, 3), (" 2 ", 2), ("2e0", 2)])
def test_whole_number(value, expected):
    assert checks.whole_number(value, "It", 1, 7) == expected


@pytest.mark.parametrize("value", [0, 8, -1, 1.5, "1.5", "", None, "x", float("nan"), float("inf"), 10 ** 400, "1e999", [], {}])
def test_whole_number_is_refused(value):
    with pytest.raises(UserError, match="It must be a whole number from 1 to 7"):
        checks.whole_number(value, "It", 1, 7)


@pytest.mark.parametrize("value, expected", [
    pytest.param(0, 0, id="F-022 F-026 zero is allowed"), (2.01, 2010), (0.0005, 0), ("4", 4000), (29.9994, 29999),
    pytest.param(30, 30000, id="the largest")])
def test_kilometres_become_whole_metres(value, expected):
    assert checks.metres(value, "R", 30000) == expected


@pytest.mark.parametrize("value", [
    pytest.param(-0.001, id="F-021 F-025 negative"), pytest.param(30.001, id="F-023 too large"), pytest.param("far", id="F-020 F-024"),
    None, "", float("nan"), float("inf"), 10 ** 400, [1]])
def test_kilometres_are_refused(value):
    with pytest.raises(UserError, match="R must be a number from 0 to 30 km"):
        checks.metres(value, "R", 30000)


@FUZZ
@given(st.sampled_from(["text", "student_email", "whole_number", "metres", "departure"]), rubbish)
def test_checks_answer_rubbish_with_a_user_error(name, value):
    more = {"text": ("it", 50), "whole_number": ("It", 1, 7), "metres": ("It", 30000)}.get(name, ())
    try:
        getattr(checks, name)(value, *more)
    except UserError as error:
        assert len(str(error)) < 200


@FUZZ
@given(rubbish, rubbish, rubbish, rubbish, rubbish, rubbish)
def test_vehicle_answers_rubbish_with_a_user_error(category, make, model, color, plate, capacity):
    for kind in (category, "CAR", "MOTORCYCLE"):
        try:
            clean = checks.vehicle(kind, make, model, color, plate, capacity)
        except UserError:
            continue
        assert 1 <= clean["passenger_capacity"] <= config.MAX_CAR_PASSENGERS


@FUZZ
@given(any_text, any_text)
def test_password_check_answers_every_text(value, repeated):
    for second in (value, repeated):
        try:
            assert checks.password(value, second, "2025cs999@student.uet.edu.pk") == value == second
        except UserError:
            pass


# ---- date and time. The clock stands still at 28 February 2028, 23:30, a leap year. ----

@pytest.fixture
def still_clock(monkeypatch):
    moment = datetime(2028, 2, 28, 23, 30, 0)
    monkeypatch.setattr(checks, "now", lambda: moment)
    return moment


def test_t001_to_t003_t012_to_t014_t016_departures(still_clock):
    moment = still_clock
    for good in (moment + timedelta(minutes=1), datetime(2028, 2, 28, 23, 59), datetime(2028, 2, 29, 7, 30),
                 datetime(2028, 3, 1), moment + timedelta(days=config.MAX_DAYS_AHEAD)):
        assert checks.departure(good) == good
    for bad in (moment, moment - timedelta(minutes=1), moment + timedelta(seconds=59), datetime(2000, 1, 1),
                moment + timedelta(days=config.MAX_DAYS_AHEAD, minutes=1), datetime.max, datetime.min):
        with pytest.raises(UserError):
            checks.departure(bad)


def test_t004_t005_not_a_moment(still_clock):
    for bad in (None, "", "2028-02-29 07:30", 1835400000, still_clock.date(), still_clock.time()):
        with pytest.raises(UserError, match="Choose a date and a time"):
            checks.departure(bad)


def test_t008_t009_a_time_with_a_zone_is_changed_to_lahore_time(still_clock):
    utc = datetime(2028, 2, 29, 2, 30, tzinfo=timezone.utc)
    assert checks.departure(utc) == datetime(2028, 2, 29, 7, 30)
    assert checks.departure(utc.astimezone(timezone(timedelta(hours=-8)))) == datetime(2028, 2, 29, 7, 30)
    with pytest.raises(UserError, match="in the future"):
        checks.departure(datetime(2028, 2, 28, 18, 30, tzinfo=timezone.utc))      # exactly now in Lahore


def test_clock_is_five_hours_ahead_of_utc():
    utc = datetime.now(timezone.utc).replace(tzinfo=None)
    assert abs((now() - utc) - timedelta(hours=5)) < timedelta(seconds=5) and now().microsecond == 0
    assert clock.PAKISTAN.utcoffset(None) == timedelta(hours=5)


def test_t017_t018_t019_time_window():
    base = datetime(2028, 2, 28, 23, 45)
    for minutes, fits in [(0, True), (29, True), (30, True), (31, False), (-30, True), (-31, False)]:
        assert matching.times_fit(base, base + timedelta(minutes=minutes)) == fits        # also over midnight


# ---- the services with rubbish instead of ids and values ----

@settings(FUZZ, max_examples=150)
@given(junction=rubbish, label=rubbish, departure=rubbish, seats=rubbish, radius=rubbish, detour=rubbish)
def test_offer_and_request_with_rubbish(shared_world, junction, label, departure, seats, radius, detour):
    world, driver, student = shared_world
    for action in (lambda: rides.publish_offer(driver, junction, label, departure, seats, radius, detour),
                   lambda: rides.publish_offer(driver, DRIVER_HOME, label, world.departure, seats, radius, detour),
                   lambda: rides.create_request(student, junction, label, departure),
                   lambda: rides.create_request(student, SARA, label, world.departure)):
        try:
            action()
        except UserError:
            pass
        else:
            for offer in rides.offers_of(driver):
                if offer["status"] == "ACTIVE":
                    rides.cancel_offer(driver, offer["id"])
            for request in rides.requests_of(student):
                if request["status"] == "ACTIVE":
                    rides.cancel_request(student, request["id"])


@settings(FUZZ, max_examples=150)
@given(record=st.one_of(st.none(), st.integers(), any_text, st.floats(), st.just(10 ** 400)), text=any_text)
def test_ids_and_reasons_with_rubbish(shared_world, record, text):
    world, driver, student = shared_world
    for action in (lambda: rides.book(student, record, record), lambda: rides.accept_booking(driver, record),
                   lambda: rides.offer_of(driver, record), lambda: rides.request_of(student, record),
                   lambda: admin.cancel_record(world.admin, "offer", record, text),
                   lambda: admin.cancel_record(world.admin, text, 1, "x"),
                   lambda: admin.change_status(world.admin, record, text, text),
                   lambda: admin.decide_vehicle(world.admin, record, False, text),
                   lambda: accounts.update_profile(student, "STUDENT", text, record, text),
                   lambda: accounts.register_student(text, text, text, text)):
        try:
            action()
        except UserError as error:
            assert "Traceback" not in str(error)
    for search in (admin.list_offers, admin.list_requests, admin.list_bookings):
        assert search(world.admin, search=text) is not None
    assert_consistent()


@settings(FUZZ, max_examples=60)
@given(any_text, any_text, any_text)
def test_login_with_rubbish(shared_world, email, password, address):
    from backend.storage.database import transaction
    try:
        accounts.login("STUDENT", email, password, address)
    except UserError:
        pass
    finally:
        with transaction() as db:
            db.run("DELETE FROM login_failures")
    assert accounts.account_of_session(email) is None


def test_half_characters_from_a_changed_request(world):
    """JSON can carry one half of an emoji, which UTF-8 and MySQL cannot save."""
    half, student = "\ud83d", world.student()
    email = world.row("accounts", student)["email"]
    for values in [(half, PASSWORD, "x"), (email, half, "x"), (email, "wrong-pass-1", half)]:
        with pytest.raises(UserError, match="password is wrong"):
            accounts.login("STUDENT", *values)
    assert accounts.account_of_session(half) is None
    accounts.logout(half)
    with pytest.raises(UserError, match="normal characters"):
        accounts.register_student("A", "2025cs999@student.uet.edu.pk", "abc12345" + half, "abc12345" + half)
    for name in (half, "a" + half):
        with pytest.raises(UserError, match="normal characters"):
            accounts.update_profile(student, "STUDENT", name)
    assert admin.list_accounts(world.admin, "STUDENT", search=half) == []


@pytest.fixture
def shared_world(world):
    """Hypothesis calls the test many times with the same fixture, which is what we want here."""
    return world, world.driver(), world.student()


def test_e_f_the_same_place_checks_for_student_and_driver(small_map):
    for junction in (None, "", "100", 100.0, 104, 106, 999, -1, True, 10 ** 30, [], {}):
        with pytest.raises(UserError):
            map_service.get().usable_vertex(junction)
    assert map_service.get().usable_vertex(100) == 0


def test_registration_number_from_the_email():
    assert checks.registration_of("2025cs999@student.uet.edu.pk") == "2025-CS-999"
    assert checks.registration_of("admin@example.com") == "ADMIN"


def test_vehicle_values_are_cleaned():
    clean = checks.vehicle(**{**CAR, "plate": " lea  1234 ", "make": " Suzuki  Motors "})
    assert (clean["registration_number"], clean["make"]) == ("LEA 1234", "Suzuki Motors")
    assert checks.vehicle("MOTORCYCLE", "a", "b", "c", "x-1", 1)["passenger_capacity"] == 1
    for plate in ("-LEA", "LEA-", "LEA--1", "LEA_1", "ل1", "A" * 21, "LEA 1;"):
        with pytest.raises(UserError):
            checks.vehicle(**{**CAR, "plate": plate})
    assert PASSWORD
