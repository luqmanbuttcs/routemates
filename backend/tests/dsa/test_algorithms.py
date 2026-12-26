"""Tests for the hand-written algorithms."""
import random

import pytest

from backend.algorithms.bfs import reachable_from
from backend.algorithms.binary_search import count_up_to
from backend.algorithms.dijkstra import build_path, shortest_distances
from backend.algorithms.haversine import haversine_metres
from backend.algorithms.merge_sort import merge_sort
from backend.core.graph import Graph
from backend.matching.detour import detour
from backend.tests.oracle import INFINITY, distances_from
from backend.tests.small_maps import FIRST, SECOND


def make_graph(vertex_count, roads):
    graph = Graph(vertex_count)
    for number, (start, end, metres) in enumerate(roads):
        graph.add_edge(start, end, metres, number)
    return graph


# ---- BFS ----

def test_bfs_first_map_only_junction_6_cannot_reach_uet():
    graph = make_graph(7, FIRST.roads)
    assert reachable_from(graph.reversed(), FIRST.uet) == [True] * 6 + [False]


def test_bfs_second_map_separate_piece():
    graph = make_graph(7, SECOND.roads)
    assert reachable_from(graph.reversed(), SECOND.uet) == [True] * 5 + [False, False]


def test_bfs_single_junction():
    assert reachable_from(Graph(1), 0) == [True]


# ---- Dijkstra ----

def test_dijkstra_first_map_from_the_driver():
    distances, _, visited = shortest_distances(make_graph(7, FIRST.roads), 0)
    assert distances == [0, 2000, 3100, 1500, 14000, 3500, 1000]
    assert visited == 7


def test_reverse_dijkstra_first_map():
    distances, _, visited = shortest_distances(make_graph(7, FIRST.roads).reversed(), FIRST.uet)
    assert distances == [14000, 12800, 12100, 14400, 0, 13400, INFINITY]
    assert visited == 6                                  # junction 6 is never settled


def test_dijkstra_counts_a_junction_once_even_with_old_heap_entries():
    # Junction 2 is first seen at 10, then again at 2. The entry with 10 must be skipped.
    distances, _, visited = shortest_distances(make_graph(3, [(0, 2, 10), (0, 1, 1), (1, 2, 1)]), 0)
    assert distances == [0, 1, 2]
    assert visited == 3


def test_dijkstra_zero_length_road_and_loop():
    distances, _, _ = shortest_distances(make_graph(2, [(0, 0, 5), (0, 1, 0)]), 0)
    assert distances == [0, 0]


def test_path_gives_road_numbers_in_travel_order():
    # Two roads join 0 and 1. The path must name the shorter one, road number 1.
    graph = make_graph(3, [(0, 1, 9), (0, 1, 4), (1, 2, 3)])
    _, previous, _ = shortest_distances(graph, 0)
    assert build_path(previous, 2) == [1, 2]
    assert build_path(previous, 0) == []


@pytest.mark.parametrize("seed", range(30))
def test_dijkstra_bfs_and_path_on_random_maps(seed):
    random.seed(seed)
    size = random.randint(1, 25)
    roads = []
    for _ in range(random.randint(0, 60)):
        roads.append((random.randrange(size), random.randrange(size), random.randint(0, 50)))
    graph = make_graph(size, roads)
    distances, previous, visited = shortest_distances(graph, 0)
    right = distances_from(roads, 0)
    assert distances == [right.get(vertex, INFINITY) for vertex in range(size)]
    assert visited == len(right)
    assert reachable_from(graph, 0) == [vertex in right for vertex in range(size)]
    for vertex in right:
        place = 0
        length = 0
        for number in build_path(previous, vertex):     # walk along the path
            assert roads[number][0] == place
            place = roads[number][1]
            length += roads[number][2]
        assert place == vertex
        assert length == right[vertex]


# ---- haversine ----

def test_haversine_known_distances():
    assert haversine_metres(31.5, 74.3, 31.5, 74.3) == 0
    # One degree of latitude on a sphere with radius 6371009 m
    assert haversine_metres(31, 74, 32, 74) == pytest.approx(111195.08, abs=0.1)
    # One degree of longitude on the equator is as long; in Lahore it is shorter
    assert haversine_metres(0, 74, 0, 75) == pytest.approx(111195.08, abs=0.1)
    assert 94000 < haversine_metres(31.5, 74, 31.5, 75) < 95500


def test_haversine_is_the_same_both_ways():
    there = haversine_metres(31.47, 74.35, 31.58, 74.36)
    assert there == pytest.approx(haversine_metres(31.58, 74.36, 31.47, 74.35))


# ---- merge sort ----

@pytest.mark.parametrize("values", [[], [1], [2, 1], [3, 1, 2, 1, 3], list(range(20)), list(range(20, 0, -1))])
def test_merge_sort_small_lists(values):
    before = list(values)
    assert merge_sort(values, key=lambda value: value) == sorted(values)
    assert values == before                              # the input is not changed


def test_merge_sort_is_stable():
    items = [(2, "a"), (1, "b"), (2, "c"), (1, "d")]
    assert merge_sort(items, key=lambda item: item[0]) == [(1, "b"), (1, "d"), (2, "a"), (2, "c")]


def test_merge_sort_with_a_key_of_three_values():
    items = [(500, 2000, "911"), (500, 1000, "912"), (500, 2000, "910")]
    assert merge_sort(items, key=lambda item: item) == sorted(items)


def test_merge_sort_random():
    random.seed(3)
    values = [random.randrange(300) for _ in range(1000)]
    assert merge_sort(values, key=lambda value: value) == sorted(values)


# ---- binary search ----

@pytest.mark.parametrize("limit, count", [(-1, 0), (0, 0), (1, 1), (2, 1), (3, 4), (4, 4), (5, 5), (99, 5)])
def test_count_up_to_with_equal_values(limit, count):
    assert count_up_to([1, 3, 3, 3, 5], limit, key=lambda value: value) == count


def test_count_up_to_empty():
    assert count_up_to([], 5, key=lambda value: value) == 0


# ---- detour ----

@pytest.mark.parametrize("pickup, onward, extra", [(2000, 12800, 800), (3100, 12100, 1200),
                                                   (1500, 14400, 1900), (3500, 13400, 2900)])
def test_detour_of_the_first_map(pickup, onward, extra):
    assert detour(pickup, onward, 14000) == extra


# ---- Dijkstra with limits (C1, C2, D) ----

def test_radius_includes_the_limit_and_leaves_the_rest_unknown():
    graph = make_graph(7, FIRST.roads)
    distances, _, visited = shortest_distances(graph, 0, radius=3500)
    assert distances == [0, 2000, 3100, 1500, INFINITY, 3500, 1000]
    assert visited == 6
    assert shortest_distances(graph, 0, radius=3499)[0][5] == INFINITY


def test_pruning_settles_a_junction_but_does_not_continue_from_it():
    # 0 to UET (1) is 10. Junction 2 costs 5 + 20 - 10 = 15 extra, and 3 can only be reached through 2.
    graph = make_graph(4, [(0, 1, 10), (0, 2, 5), (2, 3, 1), (2, 1, 20), (3, 1, 21)])
    to_uet = shortest_distances(graph.reversed(), 1)[0]
    distances, _, visited = shortest_distances(graph, 0, to_uet=to_uet, detour_limit=14)
    assert distances == [0, 10, 5, INFINITY]
    assert visited == 3
    assert shortest_distances(graph, 0, to_uet=to_uet, detour_limit=15)[0][3] == 6


def test_early_stop_waits_until_the_wanted_junction_is_settled():
    # Junction 2 is seen at 10 first, but its real distance is 2. Stopping when it is seen would be wrong.
    graph = make_graph(4, [(0, 2, 10), (0, 1, 1), (1, 2, 1), (2, 3, 50)])
    distances, _, visited = shortest_distances(graph, 0, wanted=[False, False, True, False])
    assert distances == [0, 1, 2, INFINITY]
    assert visited == 3
