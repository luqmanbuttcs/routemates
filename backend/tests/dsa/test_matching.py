"""Tests for the grid and the six variants: hand-calculated answers, then random maps."""
import math
import random

import pytest

from backend.algorithms.dijkstra import shortest_distances
from backend.algorithms.bfs import reachable_from
from backend.core.graph import Graph
from backend.matching import variants
from backend.matching.grid import GridIndex
from backend.models import RoadMap, Traveller
from backend.tests.oracle import expected_matches
from backend.tests.small_maps import FIRST, SECOND, SmallMap

VARIANTS = ["a", "b", "c0", "c1", "c2", "d"]
RANDOM_CASES = 150


def run_variant(name, small_map, driver_vertex, riders, radius, detour_limit):
    """Build everything the variant needs, run it, and return (registration, pickup, to_uet, detour)."""
    road_map = RoadMap()
    for latitude, longitude in small_map.positions:
        road_map.latitudes.append(latitude)
        road_map.longitudes.append(longitude)
    road_map.junction_ids = list(range(len(small_map.positions)))
    road_map.graph = Graph(len(small_map.positions))
    for number, (start, end, metres) in enumerate(small_map.roads):
        road_map.graph.add_edge(start, end, metres, number)
    road_map.reversed_graph = road_map.graph.reversed()
    road_map.uet = small_map.uet
    road_map.to_uet = shortest_distances(road_map.reversed_graph, small_map.uet)[0]
    road_map.can_reach_uet = reachable_from(road_map.reversed_graph, small_map.uet)
    passengers = []
    for registration, vertex in riders:
        passengers.append(Traveller(vertex, registration))
    if name == "d":
        road_map.grid = GridIndex()
        for passenger in passengers:
            latitude, longitude = small_map.positions[passenger.vertex]
            road_map.grid.add(passenger, latitude, longitude)
    match = getattr(variants, "match_" + name)
    matches, visited = match(road_map, Traveller(driver_vertex),
                             passengers, radius, detour_limit)
    assert visited >= 0
    return [(m.student.registration_number, m.pickup_metres, m.to_uet_metres, m.detour_metres) for m in matches]


HOME_RIDER = [("AtDriver", 0)]

# number, map, riders, R, L, expected registrations in order (Phase 7, D1 to D18)
HAND_CASES = [
    ("D1", FIRST, None, 4000, 2000, ["Sara", "Hamza", "Ayesha"]),
    ("D2", FIRST, None, 4000, 1900, ["Sara", "Hamza", "Ayesha"]),
    ("D3", FIRST, None, 4000, 1899, ["Sara", "Hamza"]),
    ("D4", FIRST, None, 2000, 2000, ["Sara", "Ayesha"]),
    ("D5", FIRST, None, 1999, 2000, ["Ayesha"]),
    ("D6", FIRST, None, 3500, 2900, ["Sara", "Hamza", "Ayesha", "Bilal"]),
    ("D7", FIRST, None, 0, 2000, []),
    ("D8", FIRST, None, 4000, 0, []),
    ("D9", FIRST, FIRST.riders + HOME_RIDER, 0, 0, ["AtDriver"]),
    ("D10", FIRST, [("Junction6", 6)], 4000, 2000, []),
    ("D11", FIRST, [], 4000, 2000, []),
    ("D13", SECOND, None, 4000, 2000, ["2025-CS-912", "2025-CS-910", "2025-CS-911"]),
    ("D14", SECOND, None, 4000, 500, ["2025-CS-912", "2025-CS-910", "2025-CS-911"]),
    ("D15", SECOND, None, 4000, 499, []),
    ("D16", SECOND, None, 1000, 500, ["2025-CS-912"]),
    ("D17", SECOND, None, 999, 500, []),
    ("D18", SECOND, None, 20000, 20000, ["2025-CS-912", "2025-CS-910", "2025-CS-911", "2025-CS-913"]),
]


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("case", HAND_CASES, ids=lambda case: case[0])
def test_hand_calculated_cases(variant, case):
    _, small_map, riders, radius, detour_limit, expected = case
    if riders is None:
        riders = small_map.riders
    found = run_variant(variant, small_map, 0, riders, radius, detour_limit)
    assert [match[0] for match in found] == expected


@pytest.mark.parametrize("variant", VARIANTS)
def test_distances_and_detours_of_the_first_map(variant):
    assert run_variant(variant, FIRST, 0, FIRST.riders, 4000, 2000) == [
        ("Sara", 2000, 12800, 800), ("Hamza", 3100, 12100, 1200), ("Ayesha", 1500, 14400, 1900)]


# D12 and D19 (the driver cannot reach UET) are checked by the request service before a variant runs.


def random_case(seed):
    """A made-up map whose roads are never shorter than the straight line between their ends."""
    random.seed(seed)
    size = random.randint(2, 30)
    positions = []
    for _ in range(size):
        positions.append([31.5 + random.uniform(-0.04, 0.04), 74.35 + random.uniform(-0.04, 0.04)])
    roads = []
    for _ in range(random.randint(size, size * 4)):
        start = random.randrange(size)
        end = random.randrange(size)
        # networkx is not used here; math.dist on scaled degrees is a safe upper estimate of the line
        straight = math.dist(positions[start], positions[end]) * 111300
        roads.append((start, end, math.ceil(straight * random.uniform(1.0, 1.6)) + 1))
        if random.random() < 0.6:
            roads.append((end, start, roads[-1][2]))
    riders = []
    for number in range(random.randint(0, 25)):
        riders.append((f"2025-CS-{number + 100}", random.randrange(size)))
    small_map = SmallMap(positions, roads, random.randrange(size), riders)
    driver = random.randrange(size)
    radius = random.choice([0, 1500, 3000, 5000, 9000, 50000])
    detour_limit = random.choice([0, 500, 2000, 5000, 50000])
    everyone = expected_matches(roads, small_map.uet, driver, riders, 10 ** 9, 10 ** 9)
    if everyone and seed % 3 == 0:                      # limits exactly equal to a real distance
        radius = random.choice(everyone)[1]
    if everyone and seed % 3 == 1:
        detour_limit = random.choice(everyone)[3]
    return small_map, driver, radius, detour_limit


@pytest.mark.parametrize("variant", VARIANTS)
def test_random_maps_against_networkx(variant):
    checked = 0
    with_matches = 0
    for seed in range(RANDOM_CASES):
        small_map, driver, radius, detour_limit = random_case(seed)
        expected = expected_matches(small_map.roads, small_map.uet, driver, small_map.riders, radius, detour_limit)
        if expected is None:
            continue
        found = run_variant(variant, small_map, driver, small_map.riders, radius, detour_limit)
        assert found == expected, (
            f"\nVariant {variant.upper()}, seed {seed}\nroads (start, end, metres): {small_map.roads}"
            f"\nriders: {small_map.riders}\ndriver at {driver}, UET at {small_map.uet}"
            f"\nR = {radius}, L = {detour_limit}\nexpected {expected}\nfound    {found}")
        checked += 1
        with_matches += bool(expected)
    print(f"variant {variant.upper()}: {checked} random maps, {with_matches} with at least one match")
    assert checked > 100 and with_matches > 40


# ---- grid ----

def test_grid_keeps_two_students_in_one_cell_and_removes_one():
    grid = GridIndex()
    first = Traveller(0, "one")
    second = Traveller(0, "two")
    grid.add(first, 31.5, 74.35)
    grid.add(second, 31.5, 74.35)
    assert len(list(grid.near(31.5, 74.35, 0))) == 2
    grid.remove(first, 31.5, 74.35)
    assert list(grid.near(31.5, 74.35, 0)) == [second]


def test_grid_never_misses_someone_inside_the_circle():
    from backend.algorithms.haversine import haversine_metres
    random.seed(5)
    grid = GridIndex()
    homes = []
    for number in range(200):
        home = (31.5 + random.uniform(-0.1, 0.1), 74.35 + random.uniform(-0.1, 0.1))
        student = Traveller(number, str(number))
        homes.append((student, home))
        grid.add(student, *home)
    for metres in [0, 300, 1000, 4000, 12000]:
        for _, (latitude, longitude) in homes[:20]:
            near = {student.registration_number for student in grid.near(latitude, longitude, metres)}
            for student, home in homes:
                if haversine_metres(latitude, longitude, *home) <= metres:
                    assert student.registration_number in near


def test_grid_with_a_huge_radius_is_quick():
    grid = GridIndex()
    student = Traveller(0, "one")
    grid.add(student, 31.5, 74.35)
    assert list(grid.near(31.4, 74.2, 10_000_000)) == [student]   # must not walk over millions of empty cells


def test_grid_refuses_to_remove_someone_who_is_not_there():
    grid = GridIndex()
    assert grid.near(31.5, 74.35, 1000) == []
    with pytest.raises(ValueError):
        grid.remove(Traveller(0, "one"), 31.5, 74.35)
