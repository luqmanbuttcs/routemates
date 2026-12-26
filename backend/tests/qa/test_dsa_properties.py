"""Properties that must hold for every input. Hypothesis invents the inputs, always the same ones.

When a case fails, Hypothesis makes it as small as possible and prints it.
"""
import bisect
import collections
import heapq
import itertools
import math

from hypothesis import given, settings, strategies as st

from backend.algorithms.binary_search import count_up_to
from backend.algorithms.bfs import reachable_from
from backend.algorithms.dijkstra import build_path, shortest_distances
from backend.algorithms.haversine import haversine_metres
from backend.algorithms.merge_sort import merge_sort
from backend.core.circular_queue import CircularQueue
from backend.core.graph import Graph
from backend.core.hash_table import HashTable
from backend.core.linked_list import LinkedList
from backend.core.min_heap import MinHeap
from backend.core.stack import Stack
from backend.matching import variants
from backend.matching.grid import GridIndex
from backend.models import RoadMap, Traveller
from backend.tests.oracle import expected_matches

ALL = settings(derandomize=True, deadline=None, max_examples=300)
INFINITY = float("inf")
numbers = st.integers(-1000, 1000)
steps = st.lists(st.tuples(st.sampled_from(["add", "take", "drop"]), numbers), max_size=80)
keys = st.one_of(st.integers(), st.text(max_size=5), st.tuples(st.integers(-5, 5), st.integers(-5, 5)))


# ---- structures against the ones of Python, which only tests may use ----

@ALL
@given(steps)
def test_linked_list_behaves_like_a_list(actions):
    ours, right = LinkedList(), []
    for name, value in actions:
        if name == "add":
            ours.add_first(value)
            right.insert(0, value)
        else:
            found = next((item for item in right if item % 7 == value % 7), None)
            assert ours.find(lambda item: item % 7 == value % 7) == found
            assert ours.remove(lambda item: item % 7 == value % 7) == (found is not None)
            if found is not None:
                right.remove(found)
        assert list(ours) == right and len(ours) == len(right) == sum(1 for _ in ours)


@ALL
@given(steps)
def test_heap_order_after_every_step(actions):
    ours, right = MinHeap(), []
    for name, value in actions:
        if name == "add":
            ours.push(value, str(value))
            heapq.heappush(right, value)
        elif right:
            key, text = ours.pop_min()
            assert key == heapq.heappop(right) and text == str(key)
        for place in range(1, len(ours)):                              # no parent is larger than its child
            assert ours.items[(place - 1) // 2][0] <= ours.items[place][0]
        assert len(ours) == len(right)


@ALL
@given(st.lists(st.tuples(st.sampled_from(["put", "put", "remove", "get"]), keys, numbers), max_size=120), st.integers(1, 5))
def test_hash_table_never_loses_a_key(actions, capacity):
    ours, right = HashTable(capacity), {}
    for name, key, value in actions:
        if name == "put":
            ours.put(key, value)
            right[key] = value
        elif name == "remove" and key in right:
            assert ours.remove(key) == right.pop(key)
        assert ours.get(key, "none") == right.get(key, "none") and len(ours) == len(right)
    assert dict(ours.items()) == right and len(list(ours.items())) == len(right)


@ALL
@given(steps, st.integers(1, 5))
def test_queue_is_first_in_first_out(actions, capacity):
    ours, right = CircularQueue(capacity), collections.deque()
    for name, value in actions:
        if name == "add":
            ours.enqueue(value)
            right.append(value)
        elif right:
            assert ours.dequeue() == right.popleft()
        assert len(ours) == len(right) <= len(ours.places) and 0 <= ours.front < len(ours.places)
    assert [ours.dequeue() for _ in range(len(ours))] == list(right)


@ALL
@given(steps)
def test_stack_is_last_in_first_out(actions):
    ours, right = Stack(), []
    for name, value in actions:
        if name == "add":
            ours.push(value)
            right.append(value)
        elif right:
            assert ours.peek() == right[-1] and ours.pop() == right.pop()
        assert len(ours) == len(right) and ours.is_empty() == (not right)


# ---- algorithms ----

@ALL
@given(st.lists(st.tuples(numbers, numbers)))
def test_merge_sort_is_ordered_complete_and_stable(items):
    before = list(items)
    assert merge_sort(items, lambda item: item[0]) == sorted(items, key=lambda item: item[0]) and items == before


@ALL
@given(st.lists(numbers), st.integers(-1100, 1100))
def test_binary_search_counts_like_bisect(items, limit):
    items.sort()
    assert count_up_to(items, limit, lambda value: value) == bisect.bisect_right(items, limit)


places = st.tuples(st.floats(-90, 90), st.floats(-180, 180))


@ALL
@given(places, places, places)
def test_haversine_is_a_distance(a, b, c):
    ab, ba, bc, ac = (haversine_metres(*x, *y) for x, y in ((a, b), (b, a), (b, c), (a, c)))
    assert 0 <= ab <= math.pi * 6371009 + 1 and abs(ab - ba) < 0.01 and ac <= ab + bc + 0.1


@st.composite
def maps(draw, largest=9, longest=12):
    """A random directed map: number of junctions, roads, UET, driver and riders."""
    size = draw(st.integers(1, largest))
    vertex = st.integers(0, size - 1)
    roads = draw(st.lists(st.tuples(vertex, vertex, st.integers(0, longest)), max_size=size * 4))
    return size, roads, draw(vertex), draw(vertex), draw(st.lists(vertex, max_size=8))


def graph_of(size, roads):
    graph = Graph(size)
    for number, (start, end, metres) in enumerate(roads):
        graph.add_edge(start, end, metres, number)
    return graph


@ALL
@given(maps())
def test_dijkstra_distances_cannot_be_improved(drawn):
    """The definition of a shortest distance: no road can shorten it, and a real path has this length."""
    size, roads, _, start, _ = drawn
    distances, previous, visited = shortest_distances(graph_of(size, roads), start)
    reached = reachable_from(graph_of(size, roads), start)
    assert distances[start] == 0 and visited == sum(reached)
    assert [distance < INFINITY for distance in distances] == reached
    for a, b, metres in roads:
        assert distances[b] <= distances[a] + metres
    for target in range(size):
        path = build_path(previous, target)
        here = start
        for number in path:
            assert roads[number][0] == here
            here = roads[number][1]
        if reached[target]:
            assert here == target and sum(roads[number][2] for number in path) == distances[target]


@ALL
@given(maps(), st.integers(0, 40))
def test_bounded_search_equals_the_full_one_inside_the_radius(drawn, radius):
    size, roads, _, start, _ = drawn
    full = shortest_distances(graph_of(size, roads), start)[0]
    bounded = shortest_distances(graph_of(size, roads), start, radius=radius)[0]
    assert bounded == [distance if distance <= radius else INFINITY for distance in full]


# ---- the six variants ----

NAMES = ["a", "b", "c0", "c1", "c2", "d"]


def road_map_of(size, roads, uet):
    """All junctions stand at one point, so that every length is allowed and the grid has one cell."""
    road_map = RoadMap()
    road_map.graph = graph_of(size, roads)
    road_map.uet = uet
    road_map.latitudes, road_map.longitudes = [31.5] * size, [74.3] * size
    road_map.to_uet = shortest_distances(road_map.graph.reversed(), uet)[0]
    return road_map


def run(name, road_map, driver, riders, radius, limit):
    """riders is a list of junctions. Returns (registration, pickup, to_uet, detour) in ranked order."""
    people = [Traveller(vertex, f"R{number}") for number, vertex in enumerate(riders)]
    road_map.grid = GridIndex()
    for one in people:
        road_map.grid.add(one, 31.5, 74.3)
    found = getattr(variants, "match_" + name)(road_map, Traveller(driver), people, radius, limit)[0]
    return [(m.student.registration_number, m.pickup_metres, m.to_uet_metres, m.detour_metres) for m in found]


@settings(ALL, max_examples=1500)
@given(maps(), st.integers(0, 30), st.integers(0, 30))
def test_all_variants_equal_networkx(drawn, radius, limit):
    size, roads, uet, driver, riders = drawn
    named = [(f"R{number}", vertex) for number, vertex in enumerate(riders)]
    expected = expected_matches(roads, uet, driver, named, radius, limit)
    if expected is None:                                    # such a driver is stopped before the matching
        return
    road_map = road_map_of(size, roads, uet)
    for name in NAMES:
        assert run(name, road_map, driver, riders, radius, limit) == expected, name


@ALL
@given(maps(), st.integers(0, 30), st.integers(0, 30), st.integers(0, 10), st.integers(0, 10))
def test_larger_limits_never_lose_a_match(drawn, radius, limit, more_radius, more_limit):
    size, roads, uet, driver, riders = drawn
    road_map = road_map_of(size, roads, uet)
    if road_map.to_uet[driver] == INFINITY:
        return
    for name in NAMES:
        small = run(name, road_map, driver, riders, radius, limit)
        assert set(small) <= set(run(name, road_map, driver, riders, radius + more_radius, limit + more_limit)), name
        assert small == run(name, road_map, driver, riders, radius, limit)                     # the same answer again
        assert all(road_map.to_uet[riders[int(match[0][1:])]] < INFINITY for match in small)   # nobody without a road


@ALL
@given(maps(), st.integers(0, 30))
def test_a_match_exactly_on_both_limits_stays(drawn, _):
    size, roads, uet, driver, riders = drawn
    road_map = road_map_of(size, roads, uet)
    if road_map.to_uet[driver] == INFINITY:
        return
    for registration, pickup, _, detour in run("a", road_map, driver, riders, 10 ** 6, 10 ** 6):
        for name in NAMES:
            assert registration in [m[0] for m in run(name, road_map, driver, riders, pickup, detour)]
            assert registration not in [m[0] for m in run(name, road_map, driver, riders, pickup - 1, detour)]
            assert registration not in [m[0] for m in run(name, road_map, driver, riders, pickup, detour - 1)]


def test_every_map_with_three_junctions():
    """Exhaustive: each of the 6 possible roads is missing, 1 m or 2 m long. That gives 3^6 = 729 maps.

    Every map is tried with each UET, each driver, 3 radii and 3 detour limits, and a rider at each junction.
    The right answer comes from Floyd-Warshall, which is written here and shares nothing with the application.
    """
    pairs = [(a, b) for a in range(3) for b in range(3) if a != b]
    checked = with_match = 0
    for lengths in itertools.product((None, 1, 2), repeat=6):
        roads = [(a, b, metres) for (a, b), metres in zip(pairs, lengths) if metres]
        far = [[0 if a == b else INFINITY for b in range(3)] for a in range(3)]
        for a, b, metres in roads:
            far[a][b] = metres
        for middle, a, b in itertools.product(range(3), repeat=3):
            far[a][b] = min(far[a][b], far[a][middle] + far[middle][b])
        for uet in range(3):
            road_map = road_map_of(3, roads, uet)
            for driver, radius, limit in itertools.product(range(3), (0, 1, 3), (0, 1, 3)):
                if far[driver][uet] == INFINITY:
                    continue
                expected = sorted(
                    (far[driver][v] + far[v][uet] - far[driver][uet], far[driver][v], f"R{v}") for v in range(3)
                    if far[driver][v] <= radius and far[driver][v] + far[v][uet] - far[driver][uet] <= limit)
                for name in NAMES:
                    found = run(name, road_map, driver, [0, 1, 2], radius, limit)
                    assert [(m[3], m[1], m[0]) for m in found] == expected, (name, roads, uet, driver, radius, limit)
                checked += 1
                with_match += bool(expected)
    print(f"{checked} different questions, each answered by six variants; {with_match} have a match")
    assert checked == 51759        # counted by hand-written reachability, 9 pairs of limits each
