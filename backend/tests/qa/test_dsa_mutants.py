"""Tests that the mutation run asked for: each of them notices a small mistake that no earlier test noticed."""
import math

import pytest

from backend.algorithms.dijkstra import shortest_distances
from backend.algorithms.haversine import haversine_metres
from backend.core.circular_queue import CircularQueue
from backend.core.graph import Graph
from backend.core.hash_table import HashTable
from backend.matching import variants
from backend.matching.grid import CELL_LATITUDE, GridIndex
from backend.models import RoadMap, Traveller

EVERY = ["a", "b", "c0", "c1", "c2", "d"]


def road_map_of(positions, roads, uet, riders):
    road_map = RoadMap()
    road_map.latitudes = [latitude for latitude, _ in positions]
    road_map.longitudes = [longitude for _, longitude in positions]
    road_map.graph = Graph(len(positions))
    for number, (start, end, metres) in enumerate(roads):
        road_map.graph.add_edge(start, end, metres, number)
    road_map.uet = uet
    road_map.to_uet = shortest_distances(road_map.graph.reversed(), uet)[0]
    people = [Traveller(vertex, f"R{number}") for number, vertex in enumerate(riders)]
    road_map.grid = GridIndex()
    for person in people:
        road_map.grid.add(person, *positions[person.vertex])
    return road_map, people


def line(size):
    """Junctions 0 to size - 1 in a row, 100 m apart by road, all in one place on the map. UET is the last."""
    return [(31.5, 74.3)] * size, [(number, number + 1, 100) for number in range(size - 1)]


@pytest.mark.parametrize("name", EVERY)
def test_a_length_that_was_rounded_down_never_loses_a_rider(name):
    """The road has 1000 m in the file, but the straight line has 1000.4 m. The rider stands just inside another cell."""
    rider = 3502 * CELL_LATITUDE + 1e-9
    driver = rider - math.degrees(1000.4 / 6371009)
    positions = [(driver, 74.3), (rider, 74.3), (rider + 0.01, 74.3)]
    assert 1000 < haversine_metres(*positions[0], *positions[1]) < 1001
    road_map, people = road_map_of(positions, [(0, 1, 1000), (1, 2, 1200)], 2, [1])
    found, _ = getattr(variants, "match_" + name)(road_map, Traveller(0), people, 1000, 0)
    assert [match.pickup_metres for match in found] == [1000]


def test_visited_junctions_are_counted_exactly():
    """20 junctions in a row, the only rider at junction 3, R = 500 m."""
    positions, roads = line(20)
    road_map, people = road_map_of(positions, roads, 19, [3])
    visited = {name: getattr(variants, "match_" + name)(road_map, Traveller(0), people, 500, 0)[1] for name in EVERY}
    assert visited == {"a": 20 + 17, "b": 20, "c0": 20, "c1": 6, "c2": 6, "d": 4}


@pytest.mark.parametrize("name", ["c0", "d"])
def test_no_search_when_nobody_is_near(name):
    road_map, people = road_map_of([(31.5, 74.3), (31.9, 74.3), (31.5, 74.3)], [(0, 1, 60000), (1, 2, 60000), (0, 2, 5)], 2, [1])
    assert getattr(variants, "match_" + name)(road_map, Traveller(0), people, 1000, 1000) == ([], 0)


def test_d_does_not_search_for_riders_who_cannot_reach_uet():
    positions, roads = line(4)
    road_map, people = road_map_of([*positions, (31.5, 74.3)], [*roads, (0, 4, 10)], 3, [4])
    assert variants.match_d(road_map, Traveller(0), people, 1000, 1000) == ([], 0)


@pytest.mark.parametrize("keys", [
    [f"Area {number}" for number in range(1000)], [(number // 32, number % 32) for number in range(1024)],
    [5_000_000_000 + 7 * number for number in range(1000)]], ids=["texts", "cells of the grid", "junction ids"])
def test_o040_keys_are_spread_over_the_buckets(keys):
    """A hash function that puts many keys into one chain still answers correctly, but slowly."""
    table = HashTable()
    for key in keys:
        table.put(key, True)
    assert max(len(chain) for chain in table.buckets) <= 12


def test_o038_o047_table_and_queue_double_when_they_grow():
    table, queue = HashTable(8), CircularQueue(8)
    for number in range(17):
        table.put(number, number)
    for number in range(9):
        queue.enqueue(number)
    assert len(table.buckets) == 16 and len(queue.places) == 16


def test_p053_opposite_ends_of_the_earth():
    """Rounding makes the inner value 1.0000000000000002 here, and asin would refuse that."""
    assert haversine_metres(79.0468493001319, -42.76647424435144, -79.0468493001319, 137.23352575564856) == pytest.approx(
        math.pi * 6371009, abs=1)
    for latitude in range(-89, 90):
        for longitude in range(-179, 1, 7):
            assert haversine_metres(latitude + 0.37, longitude + 0.21, -latitude - 0.37, longitude + 180.21) > 20_000_000
