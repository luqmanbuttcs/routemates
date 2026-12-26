"""Cases of docs/testing/cases.txt that no other test covers."""
import csv
import inspect
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from base64 import b64encode

import itsdangerous
import pytest
from nicegui import ui

from backend import config
from backend.algorithms.dijkstra import build_path, shortest_distances
from backend.algorithms.haversine import haversine_metres
from backend.core.graph import Graph
from backend.services import accounts, admin, matching, notifications, rides, vehicles
from backend.services.errors import AccessError, UserError
from backend.storage.database import transaction
from backend.tests.app.conftest import BIKE, HAMZA, PASSWORD, SARA
from backend.tests.app.test_pages import sign_in, user  # noqa: F401
from backend.tests.qa.reconcile import assert_consistent

SERVICES = [rides, admin, vehicles, accounts, notifications]


def count(sql, *values):
    with transaction() as db:
        return db.one(sql, values)["n"]


# ---- accounts and dashboards ----

async def test_admin_logs_out(user, world):
    await sign_in(user, world, "ADMIN")
    assert count("SELECT COUNT(*) AS n FROM sessions") == 1
    user.find("Log out").click()
    await user.should_see("Share the ride to UET", retries=40)
    assert count("SELECT COUNT(*) AS n FROM sessions") == 0


def shown_numbers(user):
    """Name -> number for the counters at the top of a dashboard."""
    labels = [label.text for label in user.client.elements.values() if isinstance(label, ui.label)]
    return {name: int(number) for number, name in zip(labels, labels[1:], strict=False) if number.isdigit()}


async def test_e_dashboard_of_the_student(user, world):
    """Zero, one and several requests, then a waiting, a confirmed, a cancelled and a completed booking."""
    student = await sign_in(user, world, "STUDENT")
    seen = []

    async def look():
        await user.open("/student")
        await user.should_see("Open requests", retries=40)
        numbers = shown_numbers(user)
        expected = {
            "Open requests": count("SELECT COUNT(*) AS n FROM ride_requests WHERE student_id = %s AND status IN "
                                   "('ACTIVE', 'BOOKED') AND departure_at > %s", student, rides.now()),
            "Waiting for a driver's answer": count("SELECT COUNT(*) AS n FROM bookings WHERE student_id = %s AND status = 'PENDING'", student),
            "Confirmed seats": count("SELECT COUNT(*) AS n FROM bookings WHERE student_id = %s AND status = 'ACCEPTED'", student),
            "Completed rides": count("SELECT COUNT(*) AS n FROM bookings WHERE student_id = %s AND status = 'COMPLETED'", student)}
        assert {name: numbers[name] for name in expected} == expected
        seen.append(tuple(expected.values()))
    await look()
    driver = world.driver()
    offer = world.offer(driver)
    first = world.request(student)
    await look()
    world.request(student, HAMZA, world.departure.replace(hour=1) + rides.timedelta(days=2))
    third = world.request(student, HAMZA, world.departure.replace(hour=1) + rides.timedelta(days=4))
    booking = rides.book(student, first, offer)
    await look()
    rides.accept_booking(driver, booking)
    rides.cancel_request(student, third)
    await look()
    world.leave(offer)
    rides.complete_offer(driver, offer)
    await look()
    assert seen == [(0, 0, 0, 0), (1, 0, 0, 0), (3, 1, 0, 0), (2, 0, 1, 0), (1, 0, 0, 1)]
    await user.open("/student/requests")
    await user.should_see("History", retries=40)
    await user.should_see("Cancelled")


async def test_f_dashboard_of_the_driver(user, world):
    driver = await sign_in(user, world, "DRIVER")
    seen = []

    async def look():
        await user.open("/driver")
        await user.should_see("Open offers", retries=40)
        numbers = shown_numbers(user)
        expected = {
            "Open offers": count("SELECT COUNT(*) AS n FROM ride_offers WHERE driver_id = %s AND status IN "
                                 "('ACTIVE', 'FULL') AND departure_at > %s", driver, rides.now()),
            "Bookings to answer": count("SELECT COUNT(*) AS n FROM bookings b JOIN ride_offers o ON o.id = b.offer_id "
                                        "WHERE o.driver_id = %s AND b.status = 'PENDING'", driver),
            "Confirmed passengers": count("SELECT COUNT(*) AS n FROM bookings b JOIN ride_offers o ON o.id = b.offer_id "
                                          "WHERE o.driver_id = %s AND b.status = 'ACCEPTED'", driver),
            "Completed rides": count("SELECT COUNT(*) AS n FROM ride_offers WHERE driver_id = %s AND status = 'COMPLETED'", driver)}
        assert {name: numbers[name] for name in expected} == expected
        seen.append(tuple(expected.values()))
    await look()
    first = world.offer(driver)
    await look()
    second = world.offer(driver, departure=world.departure + rides.timedelta(days=2))
    world.offer(driver, departure=world.departure + rides.timedelta(days=4))
    _, _, booking = world.booking(driver, first, accepted=False)
    await look()
    rides.accept_booking(driver, booking)
    rides.cancel_offer(driver, second)
    await look()
    world.leave(first)
    rides.complete_offer(driver, first)
    await look()
    assert seen == [(0, 0, 0, 0), (1, 0, 0, 0), (3, 1, 0, 0), (2, 0, 1, 0), (1, 0, 0, 1)]
    await user.open("/driver/offers")
    for title in ("Open", "Completed", "Cancelled"):
        await user.should_see(title, retries=40)


async def test_e_no_match_page(user, world):
    student = await sign_in(user, world, "STUDENT")
    await user.open(f"/student/requests/{world.request(student)}")
    await user.should_see("No ride fits yet", retries=40)
    await user.should_see("0 matching rides")


# ---- what a visitor cannot send ----

def test_no_action_takes_a_destination():
    """Gate 3 is fixed. No function that saves something has a parameter for another destination."""
    for module in SERVICES:
        for name, function in inspect.getmembers(module, inspect.isfunction):
            if function.__module__ != module.__name__:
                continue
            for parameter in inspect.signature(function).parameters:
                assert not re.search("destination|uet|gate", parameter), (name, parameter)


def test_s031_no_file_name_comes_from_a_visitor():
    """No page has a file name or a path in its address, and no page takes an upload."""
    for file in (config.PROJECT_FOLDER / "ui").rglob("*.py"):
        text = file.read_text(encoding="utf-8")
        assert "ui.upload" not in text, file
        for address in re.findall(r'@ui\.page\("([^"]+)"', text):
            assert set(re.findall(r"{(\w+)", address)) <= {"request_id", "offer_id"}, address


def test_s037_audit_log_only_grows(world):
    """Nothing in the application changes or deletes a line of the audit log."""
    for folder in ("backend/services", "backend/storage", "ui"):
        for file in (config.PROJECT_FOLDER / folder).rglob("*.py"):
            assert not re.search(r"(UPDATE|DELETE FROM|TRUNCATE)\s+audit_logs", file.read_text(encoding="utf-8")), file
    student = world.student()
    before = admin.audit_log(world.admin)
    admin.change_status(world.admin, student, "suspend", "Test")
    after = admin.audit_log(world.admin)
    assert len(after) == len(before) + 1 and after[1:] == before
    for other in (student, world.driver()):
        with pytest.raises(AccessError):
            admin.audit_log(other)


def test_no_email_service_codes_chat_payments_or_ratings():
    """These parts were left out on purpose. There is no module for them and no page."""
    for folder in ("backend/services", "backend/storage", "backend/scripts", "ui"):
        for file in (config.PROJECT_FOLDER / folder).rglob("*.py"):
            text = file.read_text(encoding="utf-8")
            assert not re.search(r"smtplib|email\.mime|sendgrid|mailgun|stripe|paypal|twilio", text), file
            for address in re.findall(r'@ui\.page\("([^"]+)"', text):
                assert not re.search("verif|otp|code|chat|pay|rating", address), address
    names = " ".join(path.name.lower() for path in (config.PROJECT_FOLDER / "backend" / "storage" / "migrations").iterdir())
    assert not re.search("verif|chat|pay|rating", names)


# ---- motorcycle ----

@pytest.mark.parametrize("field", ["make", "model", "color", "plate"])
def test_wrong_motorcycle(world, field):
    with pytest.raises(UserError):
        accounts.register_driver("Rider", world.email(), PASSWORD, PASSWORD, {**BIKE, field: " "})
    assert count("SELECT COUNT(*) AS n FROM vehicles") == 0


@pytest.mark.parametrize("seats", ["0", "2", "7", "-1"])
def test_motorcycle_seats(world, seats):
    driver = world.driver(vehicle=BIKE)
    with pytest.raises(UserError, match="exactly 1|from 1 to 1|one"):
        world.offer(driver, seats=seats)
    assert count("SELECT COUNT(*) AS n FROM ride_offers") == 0


@pytest.mark.parametrize("who", ["student", "driver", "admin"])
def test_n014_motorcycle_seat_is_free_again(world, who):
    driver = world.driver(vehicle=BIKE)
    offer = world.offer(driver, seats=1)
    student, _, booking = world.booking(driver, offer)
    assert (world.row("ride_offers", offer)["status"], world.row("ride_offers", offer)["seats_available"]) == ("FULL", 0)
    if who == "admin":
        admin.cancel_record(world.admin, "booking", booking, "Test")
    else:
        rides.cancel_booking(student if who == "student" else driver, who.upper(), booking)
    assert (world.row("ride_offers", offer)["status"], world.row("ride_offers", offer)["seats_available"]) == ("ACTIVE", 1)
    world.booking(driver, offer, junction=SARA)
    assert_consistent()


# ---- Gate 3 and paths ----

def test_l_gate_3_position():
    """The end of every route is the road position beside Gate 3, not the old junction 179 m away."""
    with open(config.PROJECT_FOLDER / "backend" / "data" / "map_info.csv", encoding="utf-8") as file:
        info = {row["key"]: row["value"] for row in csv.DictReader(file)}
    with open(config.PROJECT_FOLDER / "backend" / "data" / "nodes.csv", encoding="utf-8") as file:
        gate = [row for row in csv.DictReader(file) if row["id"] == info["uet_id"]]
    assert len(gate) == 1
    metres = haversine_metres(31.57697, 74.35668, float(gate[0]["lat"]), float(gate[0]["lon"]))
    assert metres < 30 and round(metres) == int(info["uet_junction_offset_m"])


def test_p020_wrong_target_and_wrong_predecessor():
    graph = Graph(2)
    graph.add_edge(0, 1, 5, 0)
    _, previous, _ = shortest_distances(graph, 0)
    with pytest.raises(IndexError):
        build_path(previous, 7)
    with pytest.raises(IndexError):
        build_path([None, (9, 0)], 1)


# ---- failures and restarts ----

def test_v009_matching_error_saves_nothing(world, monkeypatch):
    driver = world.driver()
    offer = world.offer(driver)
    student = world.student()
    request = world.request(student)

    def broken(*values, **named):
        raise RuntimeError("the engine failed")
    monkeypatch.setattr(matching, "VARIANTS", [(name, title, broken) for name, title, _ in matching.VARIANTS])
    with pytest.raises(RuntimeError, match="the engine failed"):
        rides.matches_for_offer(driver, offer)
    with pytest.raises(RuntimeError, match="the engine failed"):
        rides.book(student, request, offer)
    assert count("SELECT COUNT(*) AS n FROM bookings") == 0
    assert world.row("ride_offers", offer)["seats_available"] == 3
    assert_consistent()


def start_application(port):
    kept = {name: value for name, value in os.environ.items() if not name.startswith(("NICEGUI", "PYTEST"))}
    server = subprocess.Popen([sys.executable, "main.py"], cwd=config.PROJECT_FOLDER, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              env={**kept, "PORT": str(port), "APP_HOST": "127.0.0.1", "MYSQLDATABASE": config.MYSQL_DATABASE,
                                   "STORAGE_SECRET": "only-for-the-tests-" + "x" * 32})
    for _ in range(120):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2).read()
            return server
        except OSError:
            time.sleep(0.25)
    server.kill()
    raise AssertionError("the application did not start")


def test_v018_restart_keeps_people_and_bookings(world):
    """Stop the real application while a booking waits, and start it again."""
    driver = world.driver()
    student, _, booking = world.booking(driver, world.offer(driver), accepted=False)
    token = accounts.login("STUDENT", world.row("accounts", student)["email"], PASSWORD, "test")
    signer = itsdangerous.TimestampSigner("only-for-the-tests-" + "x" * 32)
    cookie = signer.sign(b64encode(json.dumps({"id": "test", "token": token}).encode())).decode()

    def page():
        request = urllib.request.Request("http://127.0.0.1:8097/student", headers={"Cookie": f"session={cookie}"})
        return urllib.request.urlopen(request, timeout=20).geturl()
    for _ in range(2):
        server = start_application(8097)
        try:
            assert page().endswith("/student")
        finally:
            server.kill()
            server.wait(10)
        assert world.row("bookings", booking)["status"] == "PENDING"
    rides.accept_booking(driver, booking)
    assert_consistent()


# ---- files of the project ----

def test_y018_example_settings_are_complete_and_without_secrets():
    text = (config.PROJECT_FOLDER / ".env.example").read_text(encoding="utf-8")
    values = dict(re.findall(r"^(?:# )?([A-Z_]+)=(.*)$", text, re.M))
    assert values["STORAGE_SECRET"].startswith("put-your-own") and values["MYSQLPASSWORD"].startswith("put-your-own")
    code = (config.PROJECT_FOLDER / "backend" / "config.py").read_text(encoding="utf-8")
    needed = {"APP_HOST", "PORT", "STORAGE_SECRET", "MYSQLHOST", "MYSQLPORT", "MYSQLUSER", "MYSQLPASSWORD", "MYSQLDATABASE",
              "COOKIE_SECURE", "CLIENT_IP_HEADER"}
    assert needed <= set(values) and all(f'"{name}"' in code for name in values)
    guide = (config.PROJECT_FOLDER / "docs" / "phases" / "RouteMates Phase 8 Deployment.md").read_text(encoding="utf-8")
    assert {"STORAGE_SECRET", "COOKIE_SECURE", "CLIENT_IP_HEADER", "MYSQLHOST"} <= set(re.findall(r"[A-Z_]{4,}", guide))


def test_y020_no_debug_mode():
    text = (config.PROJECT_FOLDER / "main.py").read_text(encoding="utf-8")
    assert "reload=False" in text and "debug" not in text.lower()
