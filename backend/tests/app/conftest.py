"""Test the services with a real MySQL server and the first small map.

These tests use their own database, routemates_test, and empty its tables before every test. They
never touch the database that the application uses. MySQL must be running: a missing server is a
failure here, not a silent skip.
"""
import csv
import os
from datetime import timedelta

import pytest

from backend import config
from backend.clock import now
from backend.services import accounts, admin, map_service, rides
from backend.storage import database
from backend.tests.small_maps import FIRST

TEST_DATABASE = os.getenv("ROUTEMATES_TEST_DATABASE", "routemates_test")
TABLES = ["audit_logs", "notifications", "bookings", "ride_requests", "ride_offers", "vehicles", "login_failures",
          "sessions", "accounts"]      # children first, because of the foreign keys
PASSWORD = "Lahore-2026-test"
CAR = {"category": "CAR", "make": "Suzuki", "model": "Alto", "color": "White", "plate": "LEA-1001", "capacity": 3}
BIKE = {"category": "MOTORCYCLE", "make": "Honda", "model": "CD 70", "color": "Red", "plate": "LEB-2002",
        "capacity": None}

# Junctions of the first small map: 0 is Ali's home, 4 is UET, and no road leads from 6 to UET.
DRIVER_HOME, SARA, HAMZA, AYESHA, UET, BILAL, CUT_OFF = 100, 101, 102, 103, 104, 105, 106


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture
def map_folder(tmp_path, monkeypatch):
    """Write the first small map as CSV files. Junction ids are 100, 101, 102 ..."""
    rows = []
    for start, end, metres in FIRST.roads:
        a = FIRST.positions[start]
        b = FIRST.positions[end]
        rows.append([100 + start, 100 + end, metres, "", "primary", f"{a[0]} {a[1]};{b[0]} {b[1]}"])
    write_csv(tmp_path / "nodes.csv", ["id", "lat", "lon"],
              [[100 + number, lat, lon] for number, (lat, lon) in enumerate(FIRST.positions)])
    write_csv(tmp_path / "edges.csv", ["from_id", "to_id", "length_m", "name", "kind", "points"], rows)
    write_csv(tmp_path / "map_info.csv", ["key", "value"], [
        ["export_date", "2026-12-26"], ["uet_id", UET], ["junctions", 7], ["directed_edges", len(rows)],
        ["total_length_m", sum(row[2] for row in rows)], ["junctions_that_cannot_reach_uet", 1]])
    write_csv(tmp_path / "areas.csv", ["name", "lat", "lon"], [["Model Town", 31.48277, 74.36560]])
    monkeypatch.setattr(config, "DATA_FOLDER", tmp_path)
    return tmp_path


@pytest.fixture
def small_map(map_folder):
    yield map_service.load()
    map_service._loaded = None


@pytest.fixture
def empty_database(monkeypatch):
    monkeypatch.setattr(config, "MYSQL_DATABASE", TEST_DATABASE)
    database.migrate()
    with database.transaction() as db:
        for table in TABLES:
            db.run(f"DELETE FROM {table}")


class World:
    """Short ways to create approved people and rides in the tests."""

    def __init__(self):
        with database.transaction() as db:
            self.admin = accounts.insert_account(db, "admin@example.com", PASSWORD, "Admin", "ADMIN", "ACTIVE")
        self.count = 0
        self.departure = (now() + timedelta(days=1)).replace(second=0)

    def email(self):
        self.count += 1
        return f"2099cs{self.count:03d}@student.uet.edu.pk"

    def student(self, name="Student", approved=True):
        account_id = accounts.register_student(name, self.email(), PASSWORD, PASSWORD)
        if approved:
            admin.change_status(self.admin, account_id, "approve")
        return account_id

    def driver(self, name="Driver", vehicle=None, approved=True):
        email = self.email()
        chosen = dict(vehicle or CAR)
        if vehicle is None:
            chosen["plate"] = f"LEA-{self.count}"
        account_id = accounts.register_driver(name, email, PASSWORD, PASSWORD, chosen)
        if approved:
            admin.change_status(self.admin, account_id, "approve")
        return account_id

    def offer(self, driver_id, seats=3, radius=4, detour=2, departure=None):
        return rides.publish_offer(driver_id, DRIVER_HOME, "Home", departure or self.departure, seats, radius, detour)

    def request(self, student_id, junction=SARA, departure=None):
        return rides.create_request(student_id, junction, "Pickup", departure or self.departure)

    def booking(self, driver_id, offer_id, accepted=True, junction=SARA, name="Student"):
        """A new student who asked for a seat. Returns (student id, request id, booking id)."""
        student_id = self.student(name)
        request_id = self.request(student_id, junction)
        booking_id = rides.book(student_id, request_id, offer_id)
        if accepted:
            rides.accept_booking(driver_id, booking_id)
        return student_id, request_id, booking_id

    def leave(self, offer_id):
        """Move a ride into the past, as if time had gone by."""
        with database.transaction() as db:
            db.run("UPDATE ride_offers SET departure_at = %s WHERE id = %s", (now() - timedelta(hours=1), offer_id))

    def row(self, table, record_id):
        with database.transaction() as db:
            return db.one(f"SELECT * FROM {table} WHERE id = %s", (record_id,))


@pytest.fixture
def world(small_map, empty_database):
    return World()
