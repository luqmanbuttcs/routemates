"""Registration, approval, login, sessions and permissions, with real MySQL."""
import re
from datetime import timedelta

import pytest

from backend import config
from backend.clock import now
from backend.services import accounts, admin, checks, rides, vehicles
from backend.services.errors import AccessError, UserError
from backend.storage.database import transaction
from backend.tests.app.conftest import BIKE, CAR, PASSWORD


@pytest.mark.parametrize("email", ["2025cs999@student.uet.edu.pk", " 2025CS999@Student.UET.edu.pk "])
def test_accepted_email(email):
    assert checks.student_email(email) == "2025cs999@student.uet.edu.pk"


@pytest.mark.parametrize("email", [
    "2025ee999@student.uet.edu.pk", "2025cs999@gmail.com", "2025cs999@uet.edu.pk", "student999@student.uet.edu.pk",
    "2025cs35@student.uet.edu.pk", "2025cs999@student.uet.edu.pk.evil.com", "2025cs999@student-uet.edu.pk",
    "x2025cs999@student.uet.edu.pk", "2025cs999@student.uet.edu.pk\nx", "٢٠٢٥cs999@student.uet.edu.pk", "", None])
def test_refused_email(email):
    with pytest.raises(UserError):
        checks.student_email(email)


@pytest.mark.parametrize("password, repeated", [
    ("short1", "short1"), ("onlyletters", "onlyletters"), ("1234567890", "1234567890"),
    ("good-pass-1", "good-pass-2"), ("2025cs999-x", "2025cs999-x"), ("a1" * 65, "a1" * 65), ("", ""), (None, None)])
def test_refused_password(password, repeated):
    with pytest.raises(UserError):
        checks.password(password, repeated, "2025cs999@student.uet.edu.pk")


def test_register_approve_login_logout(world):
    email = "2025cs999@student.uet.edu.pk"
    account_id = accounts.register_student("  Sara   Khan ", email.upper(), PASSWORD, PASSWORD)
    row = world.row("accounts", account_id)
    assert (row["email"], row["full_name"], row["status"]) == (email, "Sara Khan", "PENDING_APPROVAL")
    assert PASSWORD not in row["password_hash"] and row["password_hash"].startswith("$argon2id$")
    with pytest.raises(UserError, match="waiting for approval"):
        accounts.login("STUDENT", email, PASSWORD)
    admin.change_status(world.admin, account_id, "approve")
    token = accounts.login("STUDENT", email, PASSWORD)
    account = accounts.account_of_session(token)
    assert (account["id"], account["registration"]) == (account_id, "2025-CS-999")
    assert "password_hash" not in account
    accounts.logout(token)
    assert accounts.account_of_session(token) is None


def test_one_email_has_one_role(world):
    email = "2099cs351@student.uet.edu.pk"
    accounts.register_student("Sara", email, PASSWORD, PASSWORD)
    with pytest.raises(UserError, match="already has an account"):
        accounts.register_student("Sara", email.upper(), PASSWORD, PASSWORD)
    with pytest.raises(UserError, match="already has an account"):
        accounts.register_driver("Sara", email, PASSWORD, PASSWORD, CAR)
    with transaction() as db:
        assert db.value("SELECT COUNT(*) AS n FROM accounts WHERE email = %s", (email,)) == 1
        assert db.value("SELECT COUNT(*) AS n FROM vehicles") == 0     # the refused driver left nothing behind


def test_wrong_portal_wrong_password_and_unknown_email(world):
    student = world.student()
    email = world.row("accounts", student)["email"]
    with pytest.raises(UserError, match="Use the Student Portal"):
        accounts.login("DRIVER", email, PASSWORD)
    messages = []
    for name, password in [(email, "wrong-password-1"), ("2000cs000@student.uet.edu.pk", PASSWORD)]:
        with pytest.raises(UserError) as error:
            accounts.login("STUDENT", name, password)
        messages.append(str(error.value))
    assert messages[0] == messages[1]           # the message does not reveal which emails exist


def test_too_many_logins(world):
    email = world.row("accounts", world.student())["email"]
    for _ in range(config.MAX_FAILURES_PER_EMAIL):
        with pytest.raises(UserError, match="password is wrong"):
            accounts.login("STUDENT", email, "wrong-password-1", "10.0.0.1")
    with pytest.raises(UserError, match="Too many"):
        accounts.login("STUDENT", email, PASSWORD, "10.0.0.2")
    with transaction() as db:                   # after the waiting time it works again
        db.run("UPDATE login_failures SET attempted_at = %s", (now() - timedelta(minutes=16),))
    assert accounts.login("STUDENT", email, PASSWORD, "10.0.0.2")


def test_too_many_logins_from_one_address(world):
    for number in range(config.MAX_FAILURES_PER_ADDRESS):
        with pytest.raises(UserError, match=f"^{re.escape(accounts.WRONG_LOGIN)}$"):
            accounts.login("STUDENT", f"2001cs{number:03d}@student.uet.edu.pk", "wrong-password-1", "10.0.0.9")
    with pytest.raises(UserError, match="Too many"):
        accounts.login("STUDENT", "2001cs999@student.uet.edu.pk", "wrong-password-1", "10.0.0.9")


def test_session_ends_after_idle_time_and_after_its_full_time(world):
    email = world.row("accounts", world.student())["email"]
    for column in ("last_seen", "expires_at"):
        token = accounts.login("STUDENT", email, PASSWORD)
        assert accounts.account_of_session(token)
        with transaction() as db:
            db.run(f"UPDATE sessions SET {column} = %s", (now() - timedelta(hours=9),))
        assert accounts.account_of_session(token) is None
    assert accounts.account_of_session("made-up-token") is None


@pytest.mark.parametrize("action", ["suspend", "deactivate"])
def test_suspended_account_stops_at_once(world, action):
    student = world.student()
    email = world.row("accounts", student)["email"]
    token = accounts.login("STUDENT", email, PASSWORD)
    admin.change_status(world.admin, student, action, "Complaint")
    assert accounts.account_of_session(token) is None
    with pytest.raises(UserError):
        accounts.login("STUDENT", email, PASSWORD)
    with pytest.raises(AccessError):
        world.request(student)
    admin.change_status(world.admin, student, "reactivate")
    assert accounts.login("STUDENT", email, PASSWORD)


def test_change_password_signs_out_other_devices(world):
    student = world.student()
    email = world.row("accounts", student)["email"]
    here, elsewhere = accounts.login("STUDENT", email, PASSWORD), accounts.login("STUDENT", email, PASSWORD)
    with pytest.raises(UserError, match="current password"):
        accounts.change_password(student, "STUDENT", "wrong", "New-pass-2027", "New-pass-2027", here)
    accounts.change_password(student, "STUDENT", PASSWORD, "New-pass-2027", "New-pass-2027", here)
    assert accounts.account_of_session(here) and accounts.account_of_session(elsewhere) is None
    assert accounts.login("STUDENT", email, "New-pass-2027")


def test_only_one_admin(world):
    with pytest.raises(UserError, match="already an Admin"), transaction() as db:
        accounts.insert_account(db, "second@example.com", PASSWORD, "Second", "ADMIN", "ACTIVE")


def test_profile_changes_only_the_own_name_and_place(world):
    student = world.student()
    accounts.update_profile(student, "STUDENT", "New Name", 101, "Model Town")
    row = world.row("accounts", student)
    assert (row["full_name"], row["home_junction_id"], row["role"], row["status"]) == (
        "New Name", 101, "STUDENT", "ACTIVE")
    with pytest.raises(AccessError):
        accounts.update_profile(student, "DRIVER", "New Name")


# ---- vehicles ----

@pytest.mark.parametrize("change, message", [
    ({"category": "TRUCK"}, "car or motorcycle"), ({"make": " "}, "make"), ({"model": None}, "model"),
    ({"color": ""}, "color"), ({"plate": ""}, "registration"), ({"plate": "LEA#1"}, "letters and numbers"),
    ({"capacity": 0}, "whole number"), ({"capacity": 8}, "whole number"), ({"capacity": 2.5}, "whole number"),
    ({"capacity": None}, "whole number"), ({"capacity": "many"}, "whole number"),
    ({"category": "MOTORCYCLE", "capacity": 2}, "exactly one")])
def test_wrong_vehicle(change, message):
    with pytest.raises(UserError, match=message):
        checks.vehicle(**{**CAR, **change})


def test_vehicle_waits_until_the_account_is_approved(world):
    car = world.driver(approved=False)
    bike = world.driver(vehicle=BIKE)
    assert vehicles.current_vehicle(car)["status"] == "PENDING"
    assert (vehicles.current_vehicle(bike)["status"], vehicles.current_vehicle(bike)["passenger_capacity"]) == (
        "ACTIVE", 1)


def test_replace_vehicle_keeps_history_and_waits_for_the_admin(world):
    driver = world.driver()
    offer = world.offer(driver)
    with pytest.raises(UserError, match="open ride offers"):
        vehicles.replace_vehicle(driver, **BIKE)
    rides.cancel_offer(driver, offer)
    new = vehicles.replace_vehicle(driver, **BIKE)
    assert [row["status"] for row in vehicles.vehicles_of(driver)] == ["PENDING", "RETIRED"]
    with pytest.raises(UserError, match="waiting for approval"):
        world.offer(driver, seats=1)
    admin.decide_vehicle(world.admin, new, True)
    assert world.offer(driver, seats=1)
    assert rides.offers_of(driver)[-1]["category"] == "CAR"          # the old offer still shows the old car


def test_a_number_plate_has_one_current_owner(world):
    world.driver(vehicle=CAR)
    with pytest.raises(UserError, match="Another driver"):
        world.driver(vehicle=CAR)
