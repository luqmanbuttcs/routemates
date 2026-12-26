"""Sections A, B and C: login, email format, registration and the life of an account."""
import hashlib
from datetime import timedelta

import pytest

from backend import config
from backend.clock import now
from backend.services import accounts, admin, checks
from backend.services.errors import AccessError, UserError
from backend.storage.database import transaction
from backend.tests.app.conftest import CAR, PASSWORD
from backend.tests.qa.reconcile import assert_consistent

ROLES = ["STUDENT", "DRIVER"]
STATUSES = ["PENDING_APPROVAL", "ACTIVE", "REJECTED", "SUSPENDED", "DEACTIVATED"]


def person(world, role, approved=True):
    return world.student(approved=approved) if role == "STUDENT" else world.driver(approved=approved)


def email_of(world, account_id):
    return world.row("accounts", account_id)["email"]


def count(table):
    with transaction() as db:
        return db.value(f"SELECT COUNT(*) AS n FROM {table}")


def force_status(account_id, status):
    with transaction() as db:
        db.run("UPDATE accounts SET status = %s WHERE id = %s", (status, account_id))


def register(role, email, password=PASSWORD, repeated=None, name="Test Person", plate="NEW-1"):
    repeated = password if repeated is None else repeated
    if role == "STUDENT":
        return accounts.register_student(name, email, password, repeated)
    return accounts.register_driver(name, email, password, repeated, {**CAR, "plate": plate})


# ---- A: login ----

@pytest.mark.parametrize("role", ROLES)
def test_a001_registration_saves_a_waiting_account(world, role):
    account_id = register(role, "2025cs999@student.uet.edu.pk")
    row = world.row("accounts", account_id)
    assert (row["role"], row["status"]) == (role, "PENDING_APPROVAL")
    assert row["password_hash"].startswith("$argon2id$") and PASSWORD not in repr(row)
    with transaction() as db:
        found = db.all("SELECT status, passenger_capacity FROM vehicles WHERE driver_id = %s", (account_id,))
    assert found == ([] if role == "STUDENT" else [{"status": "PENDING", "passenger_capacity": 3}])


@pytest.mark.parametrize("role", ROLES)
def test_a002_login_creates_a_session_and_stores_only_its_hash(world, role):
    account_id = person(world, role)
    token = accounts.login(role, email_of(world, account_id), PASSWORD)
    with transaction() as db:
        row = db.one("SELECT * FROM sessions")
    assert row["token_hash"] == hashlib.sha256(token.encode()).hexdigest() and token not in repr(row)
    assert row["account_id"] == account_id
    assert row["expires_at"] - row["created_at"] == timedelta(hours=config.SESSION_HOURS)
    assert accounts.account_of_session(token)["role"] == role


@pytest.mark.parametrize("role", ROLES + ["ADMIN"])
@pytest.mark.parametrize("email, password", [
    pytest.param(None, "wrong-password-1", id="A-003 wrong password"),
    pytest.param("2000cs000@student.uet.edu.pk", PASSWORD, id="A-004 unknown email"),
    pytest.param("", PASSWORD, id="A-005 empty email"), pytest.param(None, "", id="A-006 empty password"),
    pytest.param("", "", id="A-007 both empty"), pytest.param(None, None, id="A-006 password None"),
    pytest.param(None, PASSWORD + " ", id="A-009 a space more"), pytest.param(None, PASSWORD.upper(), id="A-003 capitals"),
    pytest.param(None, "x" * 100_000, id="S-028 very long password")])
def test_wrong_login_gives_one_answer_and_no_session(world, role, email, password):
    account_id = world.admin if role == "ADMIN" else person(world, role)
    with pytest.raises(UserError) as error:
        accounts.login(role, email_of(world, account_id) if email is None else email, password)
    assert str(error.value) == accounts.WRONG_LOGIN
    assert (count("sessions"), count("login_failures")) == (0, 1)


@pytest.mark.parametrize("password", [
    pytest.param("p@55'w\"ö%;--😀x", id="A-008 special characters"), pytest.param("  my pass word 7 ", id="A-009 spaces")])
def test_unusual_passwords_work_exactly_as_typed(world, password):
    account_id = register("STUDENT", "2025cs999@student.uet.edu.pk", password)
    admin.change_status(world.admin, account_id, "approve")
    assert accounts.login("STUDENT", "2025cs999@student.uet.edu.pk", password)
    with pytest.raises(UserError):
        accounts.login("STUDENT", "2025cs999@student.uet.edu.pk", password.strip() + "x")


@pytest.mark.parametrize("role", ROLES)
def test_a010_a011_email_in_capitals_and_logout(world, role):
    token = accounts.login(role, f"  {email_of(world, person(world, role)).upper()} ", PASSWORD)
    accounts.logout(token)
    assert accounts.account_of_session(token) is None and count("sessions") == 0
    accounts.logout(token)                                  # a second click changes nothing
    accounts.logout(None)


@pytest.mark.parametrize("role", ROLES + ["ADMIN"])
def test_a013_a023_session_ends_exactly_at_its_limits(world, role):
    account_id = world.admin if role == "ADMIN" else person(world, role)
    token = accounts.login(role, email_of(world, account_id), PASSWORD)
    for column, value, alive in [
            ("last_seen", now() - timedelta(minutes=config.SESSION_IDLE_MINUTES - 1), True),
            ("last_seen", now() - timedelta(minutes=config.SESSION_IDLE_MINUTES), False),
            ("expires_at", now() + timedelta(seconds=30), True), ("expires_at", now(), False)]:
        with transaction() as db:
            db.run("UPDATE sessions SET last_seen = %s, expires_at = %s", (now(), now() + timedelta(hours=1)))
            db.run(f"UPDATE sessions SET {column} = %s", (value,))
        assert (accounts.account_of_session(token) is not None) == alive, (column, value)


@pytest.mark.parametrize("role", ROLES)
def test_a_left_over_session_of_a_closed_account_is_worthless(world, role):
    """Suspending deletes the sessions. Even if one were left, the status in MySQL decides."""
    account_id = person(world, role)
    token = accounts.login(role, email_of(world, account_id), PASSWORD)
    force_status(account_id, "SUSPENDED")
    assert accounts.account_of_session(token) is None


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("status", STATUSES)
def test_a015_a016_a017_only_active_accounts_log_in(world, role, status):
    account_id = person(world, role)
    force_status(account_id, status)
    if status == "ACTIVE":
        assert accounts.login(role, email_of(world, account_id), PASSWORD)
        return
    with pytest.raises(UserError) as error:
        accounts.login(role, email_of(world, account_id), PASSWORD)
    assert str(error.value) == accounts.WAITING_MESSAGES[status] and count("sessions") == 0


def test_a014_a024_five_failures_block_the_sixth_try_also_for_the_admin(world):
    for role, account_id in [("ADMIN", world.admin), ("DRIVER", world.driver())]:
        email = email_of(world, account_id)
        for _ in range(config.MAX_FAILURES_PER_EMAIL - 1):
            with pytest.raises(UserError, match="password is wrong"):
                accounts.login(role, email, "wrong-password-1", role)
        token = accounts.login(role, email, PASSWORD, role)            # the fifth try is still allowed
        assert token and count("login_failures") == 0                  # and success clears the counter
        for _ in range(config.MAX_FAILURES_PER_EMAIL):
            with pytest.raises(UserError, match="password is wrong"):
                accounts.login(role, email, "wrong-password-1", role)
        with pytest.raises(UserError, match="Too many"):
            accounts.login(role, email, PASSWORD, role)
        with transaction() as db:
            db.run("DELETE FROM login_failures")


@pytest.mark.parametrize("own, portal", [(a, b) for a in ROLES + ["ADMIN"] for b in ROLES + ["ADMIN"] if a != b])
def test_a020_a021_a_login_works_only_in_its_own_portal(world, own, portal):
    account_id = world.admin if own == "ADMIN" else person(world, own)
    with pytest.raises(UserError, match=f"Use the {own.capitalize()} Portal"):
        accounts.login(portal, email_of(world, account_id), PASSWORD)
    assert count("sessions") == 0


@pytest.mark.parametrize("role", ROLES)
def test_a027_registration_can_never_make_an_admin(world, role):
    account_id = register(role, "2025cs999@student.uet.edu.pk", name="ADMIN")
    assert world.row("accounts", account_id)["role"] == role
    with transaction() as db:
        assert db.value("SELECT COUNT(*) AS n FROM accounts WHERE role = 'ADMIN'") == 1


# ---- B: the email format, tried on the service itself, so without the help of any page ----

GOOD = "2025cs999@student.uet.edu.pk"
VALID = [("B-001", GOOD), ("B-002", "1999cs999@student.uet.edu.pk"), ("B-003", "2025cs001@student.uet.edu.pk"),
         ("B-004", GOOD.lower()), ("B-005", "2025Cs999@STUDENT.uet.EDU.pk"), ("B-006", f"\t {GOOD} \n"),
         ("B-015 capitals", "2025CS999@student.uet.edu.pk")]
INVALID = [
    ("B-007", "2025ee999@student.uet.edu.pk"), ("B-008", "2025cs999@gmail.com"), ("B-009", "2025cs999@uet.edu.pk"),
    ("B-010", "2025cs999@other.uet.edu.pk"), ("B-011", "cs999@student.uet.edu.pk"),
    ("B-012", "202cs999@student.uet.edu.pk"), ("B-013", "20255cs999@student.uet.edu.pk"),
    ("B-014", "2025999@student.uet.edu.pk"), ("B-015", "2025xs999@student.uet.edu.pk"),
    ("B-016", "2025cs35@student.uet.edu.pk"), ("B-017", "2025cs9990@student.uet.edu.pk"),
    ("B-018", "2025csabc@student.uet.edu.pk"), ("B-019", "2025cs999student.uet.edu.pk"), ("B-020", "2025cs999@"),
    ("B-021", f"x{GOOD}"), ("B-022", f"{GOOD}x"), ("B-023", f"{GOOD},2099cs351@student.uet.edu.pk"),
    ("B-023 space", f"{GOOD} {GOOD}"), ("B-024", ""), ("B-024 None", None), ("B-024 spaces", "   "),
    ("B-025", "2" * 10_000 + GOOD), ("B-022 line", f"{GOOD}\nx"), ("B-010 dash", "2025cs999@student-uet.edu.pk"),
    ("B-018 other digits", "٢٠٢٥cs999@student.uet.edu.pk"), ("B-021 null", f"\0{GOOD}")]


@pytest.mark.parametrize("email", [pytest.param(email, id=name) for name, email in VALID])
def test_valid_email_is_registered_in_small_letters(world, email):
    for role, plate in (("STUDENT", None), ("DRIVER", "NEW-1")):
        account_id = register(role, email)
        assert world.row("accounts", account_id)["email"] == email.strip().lower()
        with transaction() as db:
            db.run("DELETE FROM vehicles")
            db.run("DELETE FROM accounts WHERE id = %s", (account_id,))


@pytest.mark.parametrize("email", [pytest.param(email, id=name) for name, email in INVALID])
def test_invalid_email_saves_nothing(world, email):
    for role in ROLES:
        with pytest.raises(UserError, match="UET Computer Science email"):
            register(role, email)
    assert (count("accounts"), count("vehicles")) == (1, 0)          # only the Admin


# ---- C: the life of an account ----

@pytest.mark.parametrize("role", ROLES)
def test_c004_to_c007_every_status_with_every_action(world, role):
    """All 5 x 5 pairs. The allowed ones are written here again by hand, on purpose."""
    allowed = {("PENDING_APPROVAL", "approve"): "ACTIVE", ("PENDING_APPROVAL", "reject"): "REJECTED",
               ("REJECTED", "approve"): "ACTIVE", ("ACTIVE", "suspend"): "SUSPENDED",
               ("ACTIVE", "deactivate"): "DEACTIVATED", ("SUSPENDED", "reactivate"): "ACTIVE",
               ("SUSPENDED", "deactivate"): "DEACTIVATED", ("DEACTIVATED", "reactivate"): "ACTIVE"}
    account_id, bystander = person(world, role), person(world, role)
    for status in STATUSES:
        for action in admin.ACCOUNT_ACTIONS:
            force_status(account_id, status)
            logged = count("audit_logs")
            if (status, action) in allowed:
                admin.change_status(world.admin, account_id, action, "Because")
                assert world.row("accounts", account_id)["status"] == allowed[status, action]
                assert admin.audit_log(world.admin)[0]["details"].endswith(
                    f"{status} to {allowed[status, action]}")
                assert count("audit_logs") == logged + 1
            else:
                with pytest.raises(UserError, match="so you cannot"):
                    admin.change_status(world.admin, account_id, action, "Because")
                assert world.row("accounts", account_id)["status"] == status and count("audit_logs") == logged
            assert world.row("accounts", bystander)["status"] == "ACTIVE"


def test_c004_unknown_action_and_missing_account(world):
    for account_id, action in [(world.student(), "delete"), (999999, "approve"), (None, "approve"), ("x", "approve")]:
        with pytest.raises(UserError):
            admin.change_status(world.admin, account_id, action, "Because")


@pytest.mark.parametrize("role", ROLES)
def test_c008_c012_closed_account_keeps_history_and_its_email(world, role):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer)
    closed = student if role == "STUDENT" else driver
    email = email_of(world, closed)
    admin.change_status(world.admin, closed, "deactivate", "Left UET")
    assert world.row("bookings", booking)["status"] == "CANCELLED"
    assert world.row("ride_offers", offer) and world.row("ride_requests", request)
    for new_role in ROLES:
        with pytest.raises(UserError, match="already has an account"):
            register(new_role, email)
    assert_consistent()


@pytest.mark.parametrize("first", ROLES)
@pytest.mark.parametrize("second", ROLES)
def test_c009_c010_c011_one_email_one_account(world, first, second):
    account_id = register(first, GOOD)
    before = world.row("accounts", account_id)
    with pytest.raises(UserError, match="already has an account"):
        register(second, GOOD.upper(), plate="OTHER-2")
    assert world.row("accounts", account_id) == before and count("accounts") == 2


@pytest.mark.parametrize("role", ROLES)
def test_c014_nobody_changes_their_own_role_or_status(world, role):
    account_id = person(world, role)
    other = "DRIVER" if role == "STUDENT" else "STUDENT"
    for attempt in (lambda: admin.change_role(account_id, account_id, "x"),
                    lambda: admin.change_status(account_id, account_id, "approve"),
                    lambda: accounts.update_profile(account_id, other, "x"),
                    lambda: accounts.update_profile(account_id, "ADMIN", "x")):
        with pytest.raises(AccessError):
            attempt()
    accounts.update_profile(account_id, role, "New Name")
    row = world.row("accounts", account_id)
    assert (row["role"], row["status"], row["full_name"]) == (role, "ACTIVE", "New Name")


def test_c015_c016_role_change_waits_for_open_rides(world):
    driver = world.driver()
    offer = world.offer(driver)
    student, request, booking = world.booking(driver, offer)
    for account_id in (driver, student):
        with pytest.raises(UserError, match="open rides"):
            admin.change_role(world.admin, account_id, "Wrong portal")
    admin.cancel_record(world.admin, "offer", offer, "Close it")
    admin.cancel_record(world.admin, "request", request, "Close it")
    admin.change_role(world.admin, driver, "Wrong portal")
    admin.change_role(world.admin, student, "Wrong portal")
    assert (world.row("accounts", driver)["role"], world.row("accounts", student)["role"]) == ("STUDENT", "DRIVER")
    assert world.row("bookings", booking)["student_id"] == student          # history stays with the person
    with transaction() as db:
        assert db.value("SELECT status FROM vehicles WHERE driver_id = %s", (driver,)) == "RETIRED"
    assert_consistent()


def test_longest_values_fit_the_columns(world):
    """A name of 100 characters of 4 bytes, and texts one longer than allowed."""
    account_id = accounts.register_student("😀" * 100, GOOD, PASSWORD, PASSWORD)
    assert world.row("accounts", account_id)["full_name"] == "😀" * 100
    with pytest.raises(UserError, match="at most 100"):
        accounts.register_student("a" * 101, "2099cs351@student.uet.edu.pk", PASSWORD, PASSWORD)


def test_password_length_limits():
    for length, good in [(7, False), (8, True), (128, True), (129, False)]:
        value = "a1" * (length // 2) + "b" * (length % 2)
        if good:
            assert checks.password(value, value, GOOD) == value
        else:
            with pytest.raises(UserError, match="8 to 128"):
                checks.password(value, value, GOOD)
