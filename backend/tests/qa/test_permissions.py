"""Section D: every service function with every kind of caller. A hidden button is never the protection."""
import inspect

import pytest

from backend.services import accounts, admin, notifications, rides, vehicles
from backend.services.errors import AccessError
from backend.storage.database import transaction
from backend.tests.app.conftest import BIKE, DRIVER_HOME, PASSWORD, SARA
from backend.tests.qa.reconcile import assert_consistent

# function -> the only role that may call it. The arguments after the caller are real records of the test.
STUDENT_ONLY = {
    "create_request": lambda w, who: rides.create_request(who, SARA, "Pickup", w.departure),
    "cancel_request": lambda w, who: rides.cancel_request(who, w.ids["request"]),
    "book": lambda w, who: rides.book(who, w.ids["request"], w.ids["offer"]),
    "cancel_booking as student": lambda w, who: rides.cancel_booking(who, "STUDENT", w.ids["booking"]),
}
DRIVER_ONLY = {
    "publish_offer": lambda w, who: rides.publish_offer(who, DRIVER_HOME, "Home", w.departure, 1, 4, 2),
    "edit_offer": lambda w, who: rides.edit_offer(who, w.ids["offer"], DRIVER_HOME, "Home", w.departure, 1, 4, 2),
    "cancel_offer": lambda w, who: rides.cancel_offer(who, w.ids["offer"]),
    "complete_offer": lambda w, who: rides.complete_offer(who, w.ids["offer"]),
    "accept_booking": lambda w, who: rides.accept_booking(who, w.ids["booking"]),
    "reject_booking": lambda w, who: rides.reject_booking(who, w.ids["booking"]),
    "cancel_booking as driver": lambda w, who: rides.cancel_booking(who, "DRIVER", w.ids["booking"]),
    "replace_vehicle": lambda w, who: vehicles.replace_vehicle(who, **BIKE),
}
ADMIN_ONLY = {
    "change_status": lambda w, who: admin.change_status(who, w.ids["student"], "suspend", "x"),
    "change_role": lambda w, who: admin.change_role(who, w.ids["student"], "x"),
    "reset_password": lambda w, who: admin.reset_password(who, w.ids["student"], "x"),
    "decide_vehicle": lambda w, who: admin.decide_vehicle(who, w.ids["vehicle"], True),
    "cancel_record": lambda w, who: admin.cancel_record(who, "offer", w.ids["offer"], "x"),
    "read": lambda w, who: admin.read(who, "SELECT 1 AS one"),
    "dashboard": lambda w, who: admin.dashboard(who),
    "list_accounts": lambda w, who: admin.list_accounts(who, "STUDENT"),
    "activity": lambda w, who: admin.activity(who, w.ids["student"]),
    "list_offers": lambda w, who: admin.list_offers(who),
    "list_requests": lambda w, who: admin.list_requests(who),
    "list_bookings": lambda w, who: admin.list_bookings(who),
    "audit_log": lambda w, who: admin.audit_log(who),
    "compare_variants": lambda w, who: admin.compare_variants(who, w.ids["offer"]),
}
OWN_RECORD = {      # these look at the owner, and answer "does not exist" to everybody else
    "offer_of": lambda w, who: rides.offer_of(who, w.ids["offer"]),
    "matches_for_offer": lambda w, who: rides.matches_for_offer(who, w.ids["offer"]),
    "request_of": lambda w, who: rides.request_of(who, w.ids["request"]),
    "matches_for_request": lambda w, who: rides.matches_for_request(who, w.ids["request"]),
}
OWN_ROWS = ["offers_of", "requests_of", "bookings_of_student", "bookings_of_driver", "vehicles_of", "current_vehicle",
            "newest", "unread_count", "mark_read"]                     # tested in test_lists_hold_only_own_rows
OPEN_TO_ALL = ["register_student", "register_driver", "login", "account_of_session", "logout"]
OWN_ACCOUNT = ["update_profile", "change_password"]
INSIDE = ["insert_account", "insert_vehicle", "end_sessions", "require", "notify", "write_log", "lock_user", "own_offer",
          "own_booking", "check_own_request", "refuse_overlap", "check_offer", "hash_password", "password_fits",
          "token_hash", "note_attempt", "check_attempts", "open_session", "clean_reason", "contains"]    # helpers that no page calls


@pytest.fixture
def busy_world(world):
    """One offer with one pending booking, and a second person of each role."""
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer, accepted=False)
    world.ids = {"driver": driver, "offer": offer, "student": student, "request": request, "booking": booking,
                 "vehicle": world.row("ride_offers", offer)["vehicle_id"]}
    return world


def everything():
    """All rows of the tables that these attempts could change."""
    with transaction() as db:
        return {table: db.all(f"SELECT * FROM {table} ORDER BY id") for table in (
            "accounts", "vehicles", "ride_offers", "ride_requests", "bookings", "audit_logs", "notifications")}


CASES = [(name, call, role) for role, calls in (("STUDENT", STUDENT_ONLY), ("DRIVER", DRIVER_ONLY), ("ADMIN", ADMIN_ONLY))
         for name, call in calls.items()]


@pytest.mark.parametrize("name, call, role", CASES, ids=[f"{role} {name}" for name, _, role in CASES])
def test_action_refuses_every_wrong_caller(busy_world, name, call, role):
    world = busy_world
    callers = {"STUDENT": world.ids["student"], "DRIVER": world.ids["driver"], "ADMIN": world.admin}
    wrong = [account_id for owner, account_id in callers.items() if owner != role] + [0, -1, None, 999999, "1 OR 1=1"]
    before = everything()
    for who in wrong:
        with pytest.raises(AccessError):
            call(world, who)
    if role != "ADMIN":                     # the right person, but the account is not active
        for status in ("PENDING_APPROVAL", "REJECTED", "SUSPENDED", "DEACTIVATED"):
            with transaction() as db:
                db.run("UPDATE accounts SET status = %s WHERE id = %s", (status, callers[role]))
            with pytest.raises(AccessError) as error:
                call(world, callers[role])
            assert str(error.value) == accounts.WAITING_MESSAGES[status]
        with transaction() as db:
            db.run("UPDATE accounts SET status = 'ACTIVE' WHERE id = %s", (callers[role],))
    assert everything() == before           # nothing changed, not even a message


@pytest.mark.parametrize("name", [name for calls in (STUDENT_ONLY, DRIVER_ONLY) for name in calls
                                  if name not in ("create_request", "publish_offer", "replace_vehicle")] + list(OWN_RECORD))
def test_action_refuses_another_person_of_the_same_role(busy_world, name):
    world = busy_world
    calls = {**STUDENT_ONLY, **DRIVER_ONLY, **OWN_RECORD}
    other = world.student() if name in STUDENT_ONLY or "request" in name else world.driver()
    before = everything()
    with pytest.raises(AccessError, match="does not exist"):
        calls[name](world, other)
    assert everything() == before


def test_lists_hold_only_own_rows(busy_world):
    world = busy_world
    ids = world.ids
    other_driver = world.driver()
    world.offer(other_driver)
    world.booking(other_driver, rides.offers_of(other_driver)[0]["id"])
    assert [row["driver_id"] for row in rides.offers_of(ids["driver"])] == [ids["driver"]]
    assert [row["student_id"] for row in rides.requests_of(ids["student"])] == [ids["student"]]
    assert [row["id"] for row in rides.bookings_of_student(ids["student"])] == [ids["booking"]]
    assert [row["id"] for row in rides.bookings_of_driver(ids["driver"])] == [ids["booking"]]
    assert {row["driver_id"] for row in vehicles.vehicles_of(ids["driver"])} == {ids["driver"]}
    assert vehicles.current_vehicle(ids["driver"])["driver_id"] == ids["driver"]
    assert {row["account_id"] for row in notifications.newest(ids["driver"])} == {ids["driver"]}
    unread = notifications.unread_count(other_driver)
    notifications.mark_read(ids["driver"])
    assert (notifications.unread_count(ids["driver"]), notifications.unread_count(other_driver)) == (0, unread)


@pytest.mark.parametrize("role", ["STUDENT", "DRIVER"])
def test_own_account_actions_refuse_other_roles(world, role):
    account_id = world.student() if role == "STUDENT" else world.driver()
    for wrong in {"STUDENT", "DRIVER", "ADMIN"} - {role}:
        with pytest.raises(AccessError):
            accounts.change_password(account_id, wrong, PASSWORD, "New-pass-2027", "New-pass-2027")
        with pytest.raises(AccessError):
            accounts.update_profile(account_id, wrong, "x")


def test_no_service_function_is_missing_here():
    """A new function has to be put into one of the lists above, so that somebody thinks about who may call it."""
    listed = {name.split(" ")[0] for calls in (STUDENT_ONLY, DRIVER_ONLY, ADMIN_ONLY, OWN_RECORD) for name in calls}
    listed |= set(OWN_ROWS + OPEN_TO_ALL + OWN_ACCOUNT + INSIDE)
    found = {name for module in (rides, admin, vehicles, accounts, notifications)
             for name, value in inspect.getmembers(module, inspect.isfunction) if value.__module__ == module.__name__}
    assert found == listed


def test_admin_account_is_out_of_reach(world):
    """The Admin cannot be suspended, demoted or reset from the website, not even by the Admin."""
    for attempt in (lambda: admin.change_status(world.admin, world.admin, "suspend", "x"),
                    lambda: admin.change_role(world.admin, world.admin, "x"),
                    lambda: admin.reset_password(world.admin, world.admin, "x")):
        with pytest.raises(Exception, match="does not exist"):
            attempt()
    assert world.row("accounts", world.admin)["status"] == "ACTIVE"
    assert_consistent()
