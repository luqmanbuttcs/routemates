"""Section K: damaged, missing and strange map files. Each must give a clear message, never a wrong map."""
import random

import pytest

from backend.algorithms.dijkstra import build_path, shortest_distances
from backend.services import map_service
from backend.services.app_state import AppState
from backend.services.errors import UserError
from backend.storage import map_files
from backend.storage.map_files import MapFileError
from backend.tests.oracle import distances_from
from backend.tests.small_maps import FIRST


def edit(folder, name, change):
    path = folder / name
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")


def line(number, new):
    """Replace one line of a file. Line 0 is the header."""
    def change(text):
        lines = text.splitlines()
        lines[number] = new
        return "\n".join(lines) + "\n"
    return change


def without_rows(text):
    return text.splitlines()[0] + "\n"


BROKEN = {
    "K-004 empty nodes file": ("nodes.csv", lambda text: ""),
    "K-004 only the header": ("nodes.csv", without_rows),
    "K-005 empty edges file": ("edges.csv", lambda text: ""),
    "K-005 only the header of edges": ("edges.csv", without_rows),
    "K-006 missing column": ("nodes.csv", lambda text: text.replace("id,lat,lon", "id,lat,height")),
    "K-006 missing column of edges": ("edges.csv", lambda text: text.replace("length_m", "size")),
    "K-007 id is a word": ("nodes.csv", line(1, "home,31.4,74.3")),
    "K-008 the same id twice": ("nodes.csv", line(1, "101,31.4,74.3")),
    "K-009 road to an unknown junction": ("edges.csv", line(1, "100,555,14000,,primary,1 1;2 2")),
    "K-010 negative length": ("edges.csv", line(1, "100,104,-5,,primary,1 1;2 2")),
    "K-010 length is a word": ("edges.csv", line(1, "100,104,far,,primary,1 1;2 2")),
    "K-010 length with decimals": ("edges.csv", line(1, "100,104,14000.5,,primary,1 1;2 2")),
    "K-011 length differs from the total": ("edges.csv", line(1, "100,104,999999999,,primary,1 1;2 2")),
    "K-017 latitude above 90": ("nodes.csv", line(1, "100,131.4,74.3")),
    "K-017 longitude above 180": ("nodes.csv", line(1, "100,31.4,274.3")),
    "K-017 latitude nan": ("nodes.csv", line(1, "100,nan,74.3")),
    "K-018 no coordinates": ("nodes.csv", line(1, "100,,")),
    "K-018 the row ends early": ("nodes.csv", line(1, "100")),
    "K-018 a road ends early": ("edges.csv", line(1, "100,104,14000")),
    "K-018 road shape is broken": ("edges.csv", line(1, "100,104,14000,,primary,1 1;2")),
    "K-018 road without a shape": ("edges.csv", line(1, "100,104,14000,,primary,")),
    "K-019 totals from another map": ("map_info.csv", lambda text: text.replace("junctions,7", "junctions,8")),
    "K-019 no UET": ("map_info.csv", lambda text: text.replace("uet_id,104\n", "")),
    "K-019 unknown UET": ("map_info.csv", lambda text: text.replace("uet_id,104", "uet_id,900")),
    "K-019 wrong number of cut-off junctions": (
        "map_info.csv", lambda text: text.replace("cannot_reach_uet,1", "cannot_reach_uet,0")),
    "V-007 binary rubbish": ("nodes.csv", lambda text: "\x00\x01\x02" * 50),
}


@pytest.mark.parametrize("name", BROKEN)
def test_broken_file_is_refused(map_folder, name):
    file_name, change = BROKEN[name]
    edit(map_folder, file_name, change)
    with pytest.raises(MapFileError) as error:
        map_service.load()
    assert 10 < len(str(error.value)) < 300 and "Traceback" not in str(error.value)


@pytest.mark.parametrize("file_name", ["nodes.csv", "edges.csv", "map_info.csv"])
def test_k002_k003_missing_file(map_folder, file_name):
    (map_folder / file_name).unlink()
    with pytest.raises(MapFileError, match=f"{file_name} is missing"):
        map_service.load()


def test_bytes_that_are_not_utf8(map_folder):
    (map_folder / "nodes.csv").write_bytes(b"id,lat,lon\n100,\xff\xfe,74\n")
    with pytest.raises(MapFileError):
        map_service.load()


def test_a_file_that_may_not_be_read(map_folder, monkeypatch):
    def refuse(*values, **named):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr("builtins.open", refuse)
    with pytest.raises(MapFileError, match="could not be read"):
        map_files.read_rows("nodes.csv")


def test_missing_areas_are_allowed(map_folder):
    (map_folder / "areas.csv").unlink()
    assert map_service.load().areas == []


def test_the_application_starts_with_a_broken_map_and_says_so(map_folder, empty_database):
    edit(map_folder, "nodes.csv", lambda text: "")
    state = AppState()
    state.start()
    assert state.map_problem and state.database_problem is None


def test_k012_to_k016_directions_cut_off_and_parallel_roads(small_map):
    graph = small_map.road_map.graph
    vertex = small_map.vertex
    assert [end for end, _, _ in graph.neighbours(vertex(106))] == []            # one-way road 100 to 106 only
    assert vertex(106) in [end for end, _, _ in graph.neighbours(vertex(100))]
    assert not small_map.can_reach_uet(vertex(106)) and small_map.metres_to_uet(106) == float("inf")
    for junction, text in [(106, "No road leads"), (104, "already at UET"), (999, "Choose a place"), ("100", "Choose a place")]:
        with pytest.raises(UserError, match=text):
            small_map.usable_vertex(junction)


def test_k020_two_loads_give_the_same_map(small_map):
    first = small_map.road_map
    second = map_service.MapService(map_files.read_map_files()).road_map
    assert (first.to_uet, first.junction_ids, first.can_reach_uet) == (second.to_uet, second.junction_ids, second.can_reach_uet)


def test_k016_the_shorter_of_two_parallel_roads_is_used(map_folder):
    edit(map_folder, "edges.csv", lambda text: text + "100,104,9000,Short cut,primary,31.47198 74.3561;31.5799 74.3561\n")
    total = sum(road[2] for road in FIRST.roads) + 9000
    edit(map_folder, "map_info.csv", lambda text: text.replace(
        f"directed_edges,{len(FIRST.roads)}", f"directed_edges,{len(FIRST.roads) + 1}").replace(
        f"total_length_m,{total - 9000}", f"total_length_m,{total}"))
    service = map_service.load()
    assert service.metres_to_uet(100) == 9000
    previous = shortest_distances(service.road_map.graph, service.vertex(100))[1]
    assert [service.road_map.roads[number].name for number in build_path(previous, service.road_map.uet)] == ["Short cut"]


# ---- the real map of Lahore ----

@pytest.fixture(scope="module")
def lahore():
    yield map_service.load()
    map_service._loaded = None


def test_real_map_against_networkx(lahore):
    """The distances of all 7,723 junctions to Gate 3, and from 5 random starts, equal those of networkx."""
    road_map = lahore.road_map
    roads = [(road_map.vertex_of_id.get(r.from_id), road_map.vertex_of_id.get(r.to_id), r.metres) for r in road_map.roads]
    back = distances_from([(end, start, metres) for start, end, metres in roads], road_map.uet)
    assert len(road_map.to_uet) == 7723
    assert road_map.to_uet == [back.get(vertex, float("inf")) for vertex in range(7723)]
    for start in random.Random(1).sample(range(7723), 5):
        there = distances_from(roads, start)
        assert shortest_distances(road_map.graph, start)[0] == [there.get(v, float("inf")) for v in range(7723)]


def test_l_routes_from_every_side_join_and_end_at_the_gate(lahore):
    """200 random junctions and the four sides of the map. Each route uses joined, one-way-correct roads."""
    road_map = lahore.road_map
    usable = [v for v in range(7723) if road_map.can_reach_uet[v] and v != road_map.uet]
    sides = {"L-006 west": min(usable, key=road_map.longitudes.__getitem__), "L-007 east": max(usable, key=road_map.longitudes.__getitem__),
             "L-009 south": min(usable, key=road_map.latitudes.__getitem__), "L-008 north": max(usable, key=road_map.latitudes.__getitem__)}
    old_junction = 6248821812
    for start in list(sides.values()) + random.Random(2).sample(usable, 200):
        distances, previous, _ = shortest_distances(road_map.graph, start)
        here, metres = road_map.junction_ids[start], 0
        for number in build_path(previous, road_map.uet):
            road = road_map.roads[number]
            assert road.from_id == here
            here, metres = road.to_id, metres + road.metres
        assert here == road_map.junction_ids[road_map.uet] != old_junction
        assert metres == distances[road_map.uet] == road_map.to_uet[start]


def test_c0_and_d_depend_on_this_no_road_is_shorter_than_the_straight_line(lahore):
    from backend.algorithms.haversine import haversine_metres
    road_map = lahore.road_map
    worst = 0
    for road in road_map.roads:
        a, b = road_map.vertex_of_id.get(road.from_id), road_map.vertex_of_id.get(road.to_id)
        straight = haversine_metres(road_map.latitudes[a], road_map.longitudes[a], road_map.latitudes[b], road_map.longitudes[b])
        worst = max(worst, straight - road.metres)
    assert worst <= 1                                       # rounding to whole metres only


def test_l_clicks_on_and_off_the_map(lahore):
    gate = lahore.position(lahore.road_map.uet)
    assert lahore.snap(*gate).junction_id != lahore.road_map.junction_ids[lahore.road_map.uet]   # never the destination itself
    for latitude, longitude in [(0, 0), (90, 180), (-90, -180), (31.0, 74.3), (24.86, 67.0), (1e9, 1e9)]:
        with pytest.raises(UserError, match="within 1 km"):
            lahore.snap(latitude, longitude)
