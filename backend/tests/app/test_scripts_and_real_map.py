"""The scripts for the Admin, demo data and backup, and the real road map of Lahore."""
import pytest

from backend.algorithms.dijkstra import build_path, shortest_distances
from backend.scripts import backup, create_admin, seed_demo
from backend.scripts.gate_position import GATE
from backend.services import accounts, admin, map_service, rides
from backend.services.errors import UserError
from backend.storage import database, map_files
from backend.tests.app.conftest import PASSWORD, TABLES


@pytest.fixture(scope="module")
def lahore():
    yield map_service.load()
    map_service._loaded = None


def answer_with(monkeypatch, texts, passwords):
    texts, passwords = iter(texts), iter(passwords)
    monkeypatch.setattr("builtins.input", lambda question: next(texts))
    monkeypatch.setattr("getpass.getpass", lambda question: next(passwords))


def test_create_one_admin_and_reset_the_password(empty_database, monkeypatch, capsys):
    answer_with(monkeypatch, ["Boss@Example.com", "The Boss"], [PASSWORD, PASSWORD])
    create_admin.create()
    token = accounts.login("ADMIN", "boss@example.com", PASSWORD)
    with pytest.raises(UserError, match="already an Admin"):
        create_admin.create()
    answer_with(monkeypatch, [], ["Another-pass-1", "Another-pass-1"])
    create_admin.reset_password()
    assert accounts.account_of_session(token) is None
    assert accounts.login("ADMIN", "boss@example.com", "Another-pass-1")
    assert PASSWORD not in capsys.readouterr().out


def test_admin_cannot_take_a_student_address(empty_database, monkeypatch):
    answer_with(monkeypatch, ["2025cs999@student.uet.edu.pk", "Boss"], [PASSWORD, PASSWORD])
    with pytest.raises(UserError, match="no Student or Driver"):
        create_admin.create()


def test_backup_and_restore(world, tmp_path):
    driver = world.driver()
    world.booking(driver, world.offer(driver))
    before = admin.dashboard(world.admin)
    path = backup.save(tmp_path)
    with pytest.raises(database.StorageError, match="not empty"):
        backup.restore(path)
    with database.transaction() as db:
        for table in TABLES:
            db.run(f"DELETE FROM {table}")
    backup.restore(path)
    assert admin.dashboard(world.admin) == before
    assert rides.offers_of(driver)[0]["departure_at"] == world.departure


def test_demo_data_gives_matches_on_the_real_map(lahore, empty_database):
    with database.transaction() as db:
        admin_id = accounts.insert_account(db, "admin@example.com", PASSWORD, "Admin", "ADMIN", "ACTIVE")
    assert seed_demo.seed(PASSWORD) == 12
    assert seed_demo.seed(PASSWORD) == 0
    offers = admin.list_offers(admin_id)
    found = [admin.compare_variants(admin_id, offer["id"]) for offer in offers]
    assert all(result["same"] for _, _, results in found for result in results)
    assert sum(len(results[0]["matches"]) for _, _, results in found) >= 4


def test_every_area_has_a_connected_route_to_gate_3(lahore):
    """Consecutive roads must join, their lengths must add up, and the route must end at the gate."""
    road_map = lahore.road_map
    for name, latitude, longitude in lahore.areas:
        start = road_map.vertex_of_id.get(lahore.snap(latitude, longitude).junction_id)
        distances, previous, _ = shortest_distances(road_map.graph, start)
        here, metres = road_map.junction_ids[start], 0
        for number in build_path(previous, road_map.uet):
            road = road_map.roads[number]
            assert road.from_id == here, name
            here, metres = road.to_id, metres + road.metres
        assert here == road_map.junction_ids[road_map.uet]
        assert metres == distances[road_map.uet] == road_map.to_uet[start], name


def test_gate_3_is_reached_only_on_its_own_side_of_the_road(lahore):
    """Gate 3 lies on the eastbound side of G.T. Road, so the last piece of every route comes from the west."""
    roads = map_files.read_map_files().roads
    gate = lahore.road_map.junction_ids[lahore.road_map.uet]
    last = [road for road in roads if road.to_id == gate]
    assert last
    for road in last:
        assert road.points[-2][1] < road.points[-1][1]
    position = lahore.position(lahore.road_map.uet)
    assert abs(position[0] - GATE[0]) < 0.0005 and abs(position[1] - GATE[1]) < 0.0005
