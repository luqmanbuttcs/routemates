"""Second lines of defence, which normal use never reaches, and the scripts that are started by hand."""
import json
import shutil
import sys

import pytest
from nicegui import ui

from backend import config
from backend.algorithms.bfs import reachable_from
from backend.clock import now
from backend.scripts import backup, place_gate
from backend.services import accounts, admin, checks, lifecycle, map_service, matching, rides, vehicles
from backend.services.errors import UserError
from backend.storage.database import StorageError, transaction
from backend.tests.app.conftest import AYESHA, BILAL, CAR, DRIVER_HOME, HAMZA, PASSWORD, SARA, TABLES
from backend.tests.app.test_pages import sign_in, user  # noqa: F401
from backend.tests.qa.reconcile import assert_consistent


def change(table, record, **values):
    with transaction() as db:
        columns = ", ".join(f"{column} = %s" for column in values)
        db.run(f"UPDATE {table} SET {columns} WHERE id = %s", (*values.values(), record))


# ---- guards of the services ----

def test_seats_never_leave_their_limits(world):
    offer = world.offer(world.driver(), seats=1)
    for steps in ([-1, -1], [+1]):
        with pytest.raises(UserError, match="No seat"), transaction() as db:
            locked = lifecycle.lock_offer(db, offer)
            for step in steps:
                lifecycle.change_seats(db, locked, step)
    assert world.row("ride_offers", offer)["seats_available"] == 1


def test_a_driver_without_a_vehicle_cannot_publish(world):
    driver = world.driver()
    change("vehicles", vehicles.current_vehicle(driver)["id"], status="RETIRED", retired_at=now())
    with pytest.raises(UserError, match="Register a vehicle first"):
        world.offer(driver)


def test_a_second_current_vehicle_is_refused(world):
    driver = world.driver()
    with pytest.raises(UserError, match="already have a current vehicle"), transaction() as db:
        vehicles.insert_vehicle(db, driver, checks.vehicle(**{**CAR, "plate": "LEZ-9999"}))
    assert len(vehicles.vehicles_of(driver)) == 1


@pytest.mark.parametrize("table, values, reason", [
    ("ride_offers", {"status": "CANCELLED"}, "no longer open"), ("ride_offers", {"departure_at": "2026-01-01 08:00:00"}, "no longer open"),
    ("ride_requests", {"status": "CANCELLED"}, "no longer needs"), ("ride_offers", {"status": "FULL", "seats_available": 0}, "No seat is left")])
def test_acceptance_looks_at_everything_again(world, table, values, reason):
    """Such a mixture cannot come from the services. The acceptance still refuses it and saves nothing."""
    driver = world.driver()
    offer = world.offer(driver)
    _, request, booking = world.booking(driver, offer, accepted=False)
    change(table, offer if table == "ride_offers" else request, **values)
    seats = world.row("ride_offers", offer)["seats_available"]
    with pytest.raises(UserError, match=reason):
        rides.accept_booking(driver, booking)
    assert world.row("bookings", booking)["status"] == "PENDING" and world.row("ride_offers", offer)["seats_available"] == seats


def test_a_missing_request_and_impossible_times(world):
    with pytest.raises(UserError, match="does not exist"), transaction() as db:
        lifecycle.lock_request(db, 999999)
    from datetime import datetime, timedelta, timezone
    with pytest.raises(UserError, match="Choose a date"):
        checks.departure(datetime.min.replace(tzinfo=timezone(timedelta(hours=14))))


# ---- pages when something unexpected happens ----

async def test_a_button_shows_no_details_of_an_unexpected_error(user, world, monkeypatch, caplog):  # noqa: F811
    student = await sign_in(user, world, "STUDENT")

    def broken(*values, **named):
        raise RuntimeError("secret detail of the code")
    monkeypatch.setattr(accounts, "update_profile", broken)
    await user.open("/student/profile")
    await user.should_see("Save name and place", retries=40)
    user.find("Save name and place").click()
    await user.should_see("Something went wrong on our side", retries=40)
    await user.should_not_see("secret detail")
    assert "secret detail" in caplog.text and world.row("accounts", student)["full_name"]
    assert all(button.enabled for button in user.client.elements.values() if isinstance(button, ui.button))
    caplog.clear()


async def test_logout_works_without_the_database(user, world, monkeypatch, caplog):  # noqa: F811
    await sign_in(user, world, "STUDENT")

    def away(*values):
        raise StorageError("MySQL is away")
    monkeypatch.setattr(accounts, "logout", away)
    user.find("Log out").click()
    await user.should_see("Share the ride to UET", retries=40)
    monkeypatch.undo()
    await user.open("/student")
    await user.should_see("Log in", retries=40)


async def test_leaving_the_page_during_a_question_changes_nothing(user, world, caplog):  # noqa: F811
    offer = world.offer(await sign_in(user, world, "DRIVER"))
    await user.open(f"/driver/offers/{offer}")
    await user.should_see("Cancel offer", retries=40)
    user.find(kind=ui.button, content="Cancel offer").click()
    await user.should_see("Cancel this offer?", retries=40)
    user.client.delete()                            # the visitor closes the page while the question is open
    await user.open("/driver")
    await user.should_see("Log out", retries=40)
    assert world.row("ride_offers", offer)["status"] == "ACTIVE"
    assert not [record for record in caplog.records if record.levelname == "ERROR"]


# ---- scripts ----

@pytest.fixture
def real_files(tmp_path, monkeypatch):
    for name in ("nodes.csv", "edges.csv", "map_info.csv", "areas.csv"):
        shutil.copy(config.DATA_FOLDER / name, tmp_path)
    monkeypatch.setattr(config, "DATA_FOLDER", tmp_path)
    return tmp_path


def test_place_gate_changes_nothing_twice(real_files):
    before = (real_files / "edges.csv").read_bytes()
    with pytest.raises(SystemExit, match="already on the map"):
        place_gate.main()
    assert (real_files / "edges.csv").read_bytes() == before


def test_place_gate_cuts_one_road_of_the_real_map(real_files, capsys):
    """Take the gate out of a copy of the real map, put it in again, and get the same map."""
    nodes_header, nodes = place_gate.read("nodes.csv")
    edges_header, edges = place_gate.read("edges.csv")
    into, out = [edge for edge in edges if edge[1] == "1"], [edge for edge in edges if edge[0] == "1"]
    assert len(into) == len(out) == 1
    joined = [into[0][0], out[0][1], str(int(into[0][2]) + int(out[0][2])), *into[0][3:5], into[0][5] + ";" + out[0][5].split(";", 1)[1]]
    place_gate.write("nodes.csv", nodes_header, [node for node in nodes if node[0] != "1"])
    place_gate.write("edges.csv", edges_header, [joined if edge is into[0] else edge for edge in edges if edge is not out[0]])
    place_gate.main()
    assert "uet_id: 1" in capsys.readouterr().out
    service = map_service.load()
    assert service.road_map.junction_ids[service.road_map.uet] == 1 and len(service.road_map.junction_ids) == len(nodes)
    _, again = place_gate.read("edges.csv")
    assert len(again) == len(edges)
    for old, new in ((into[0], next(e for e in again if e[1] == "1")), (out[0], next(e for e in again if e[0] == "1"))):
        assert old[:2] == new[:2] and abs(int(old[2]) - int(new[2])) <= 1
    assert sum(reachable_from(service.road_map.reversed_graph, service.road_map.uet)) == len(nodes) - 149


@pytest.mark.parametrize("nodes, edges, gate, reason", [
    ([[2, "0", "0"], [3, "0", "0.01"]], [[2, 3, 1112, "", "primary", "0 0;0 0.01"]], (1, 1), "nearest road is"),
    ([[2, "0", "0"], [3, "0", "0.01"]], [[2, 3, 1112, "", "primary", "0 0;0 0.01"], [3, 2, 1112, "", "primary", "0 0.01;0 0"]], (0, 0.005), "two-way")])
def test_place_gate_refuses_a_wrong_place(nodes, edges, gate, reason):
    with pytest.raises(SystemExit, match=reason):
        place_gate.split_road(nodes, edges, gate)


def test_backup_from_the_command_line(world, tmp_path, monkeypatch, capsys):
    world.booking(driver := world.driver(), world.offer(driver))
    path = backup.save(tmp_path)
    monkeypatch.setattr(sys, "argv", ["backup", "--restore", str(path)])
    with pytest.raises(SystemExit, match="not empty"):
        backup.main()
    with transaction() as db:
        for table in TABLES:
            db.run(f"DELETE FROM {table}")
    backup.main()
    content = json.loads(path.read_text(encoding="utf-8"))
    rows = sum(len(content[table]) for table in backup.TABLES)
    assert f"Restored {rows} rows" in capsys.readouterr().out
    assert_consistent()
    monkeypatch.setattr(backup, "save", lambda: "backups/file.json")
    monkeypatch.setattr(sys, "argv", ["backup"])
    backup.main()
    assert "Saved backups/file.json" in capsys.readouterr().out


# ---- mistakes in copies of the services that no test noticed at first ----

def test_a_student_sees_the_smallest_detour_first_not_the_nearest_driver(world):
    """By hand: pickup and detour are 2000/800, 3500/1900, 5500/4900 and 5100/5800 m. The last two change places by pickup."""
    offers = [rides.publish_offer(world.driver(), start, "Home", world.departure, 3, 30, 30) for start in (HAMZA, BILAL, AYESHA, DRIVER_HOME)]
    student = world.student()
    found = rides.matches_for_request(student, world.request(student, SARA))
    assert [(m.pickup_metres, m.detour_metres) for m in found] == [(2000, 800), (3500, 1900), (5500, 4900), (5100, 5800)]
    assert [m.offer["id"] for m in found] == offers[::-1]


def test_the_matching_itself_refuses_an_offer_without_seats(world):
    """MySQL does not allow an ACTIVE offer with 0 seats, so the services never send one."""
    driver = world.driver()
    offer = rides.offer_of(driver, world.offer(driver))
    student = world.student()
    request = {**rides.request_of(student, world.request(student)), "email": world.row("accounts", student)["email"]}
    assert matching.match_pair(offer, request) and matching.passengers_for_offer(offer, [request])
    empty = {**offer, "seats_available": 0}
    assert matching.match_pair(empty, request) is None and matching.passengers_for_offer(empty, [request]) == []


@pytest.mark.parametrize("action", ["suspend", "deactivate"])
def test_an_old_session_stays_dead_after_a_reactivation(world, action):
    student = world.student()
    token = accounts.login("STUDENT", world.row("accounts", student)["email"], PASSWORD)
    admin.change_status(world.admin, student, action, "Test")
    admin.change_status(world.admin, student, "reactivate")
    assert accounts.account_of_session(token) is None
