"""Sections O and P by hand: every operation of every structure and algorithm, with its borders and errors."""
import math
import random

import pytest

from backend.algorithms.bfs import reachable_from
from backend.algorithms.binary_search import count_up_to
from backend.algorithms.dijkstra import INFINITY, build_path, count_true, shortest_distances
from backend.algorithms.haversine import EARTH_RADIUS_METRES, haversine_metres
from backend.algorithms.merge_sort import merge, merge_sort
from backend.core.circular_queue import CircularQueue
from backend.core.graph import Graph
from backend.core.hash_table import HashTable, key_to_number
from backend.core.linked_list import LinkedList
from backend.core.min_heap import MinHeap
from backend.core.stack import Stack


def linked(*values):
    """A list that holds these values from head to tail."""
    chain = LinkedList()
    for value in reversed(values):
        chain.add_first(value)
    return chain


def nodes(chain):
    """Walk the nodes themselves, so that a wrong size or a circle is seen."""
    found, node = [], chain.head
    while node is not None and len(found) <= 1000:
        found.append(node.value)
        node = node.next
    assert len(chain) == len(found)
    return found


# ---- linked list ----

def test_o001_o005_o012_empty_and_first():
    chain = LinkedList()
    assert (nodes(chain), chain.head, list(chain)) == ([], None, [])
    assert chain.find(lambda value: True) is None and chain.remove(lambda value: True) is False      # O-012
    chain.add_first("b")
    chain.add_first("a")
    assert nodes(chain) == ["a", "b"]                                                                # O-002
    assert chain.remove(lambda value: value == "a") and nodes(chain) == ["b"]                        # O-005
    assert chain.remove(lambda value: True) and nodes(chain) == [] and chain.head is None            # O-011


def test_o006_to_o010_o014_o015_remove_and_find():
    chain = linked(1, 2, 2, 3)
    assert [chain.find(lambda value: value == wanted) for wanted in (1, 2, 3, 4)] == [1, 2, 3, None]
    assert chain.remove(lambda value: value == 3) and nodes(chain) == [1, 2, 2]                      # the last node
    assert chain.remove(lambda value: value == 2) and nodes(chain) == [1, 2]                         # only one of two
    assert chain.remove(lambda value: value == 9) is False and nodes(chain) == [1, 2]
    chain.add_first(0)
    assert nodes(chain) == list(chain) == [0, 1, 2]


def test_list_can_hold_none_and_is_read_twice():
    chain = linked(None, 0, "")
    assert list(chain) == list(chain) == [None, 0, ""]


# ---- min heap ----

def test_o016_o017_o019_o020_o024_o025_heap_borders():
    heap = MinHeap()
    assert heap.is_empty() and len(heap) == 0
    with pytest.raises(IndexError):
        heap.pop_min()
    heap.push(5, "five")
    assert heap.items[0] == (5, "five") and len(heap) == 1                      # the root is the smallest: a peek
    assert heap.pop_min() == (5, "five") and heap.is_empty()
    with pytest.raises(IndexError):
        heap.pop_min()


def test_o021_o022_o023_equal_and_negative_keys():
    heap = MinHeap()
    for key, value in [(2, "a"), (-1, "b"), (2, "c"), (-1, "b"), (0.5, "d"), (INFINITY, "e")]:
        heap.push(key, value)
    assert [heap.pop_min()[0] for _ in range(6)] == [-1, -1, 0.5, 2, 2, INFINITY]


# ---- hash table ----

def test_o028_o031_o034_empty_table():
    table = HashTable()
    assert len(table) == 0 and list(table.items()) == [] and table.get("x") is None and table.get("x", 7) == 7
    with pytest.raises(KeyError):
        table.remove("x")
    assert len(table) == 0


def test_o035_o036_o037_o040_every_key_in_one_chain():
    """Keys 0, 16, 32 ... all belong to bucket 0 of 16. No value may get lost, also after removing the middle."""
    table = HashTable(16)
    keys = [16 * number for number in range(20)]
    for key in keys:
        table.put(key, f"value {key}")
    assert len(table.buckets) == 16 and len(table.buckets[0]) == 20
    assert [table.get(key) for key in keys] == [f"value {key}" for key in keys]
    for key in (keys[10], keys[0], keys[-1]):
        assert table.remove(key) == f"value {key}"
    assert [table.get(key) for key in keys if table.get(key)] == [f"value {k}" for k in keys if k not in (keys[10], keys[0], keys[-1])]


def test_o038_table_grows_exactly_above_two_per_bucket():
    table = HashTable(2)
    for key in range(4):
        table.put(key, key)
    assert len(table.buckets) == 2
    table.put(4, 4)
    assert len(table.buckets) == 4 and [table.get(key) for key in range(5)] == list(range(5))


def test_o032_o039_same_key_replaces_and_none_is_a_value():
    table = HashTable()
    table.put("a", 1)
    table.put("a", None)
    assert len(table) == 1 and table.get("a", "missing") is None


def test_keys_that_look_alike():
    table = HashTable(1)
    for key in ("1", 1, (1,), ("1",), (1, 1), "", (), -1, 10 ** 30, "ab", "ba"):
        table.put(key, repr(key))
    assert len(table) == 11 and all(table.get(key) == repr(key) for key, _ in table.items())
    for wrong in (1.5, None, ["a"], b"a"):
        with pytest.raises(TypeError):
            table.put(wrong, 1)
    assert key_to_number(-5) >= 0 and key_to_number("ab") != key_to_number("ba")


# ---- circular queue ----

def test_o041_to_o050_queue_with_two_places():
    queue = CircularQueue(2)
    with pytest.raises(IndexError):
        queue.dequeue()
    queue.enqueue(1)
    queue.enqueue(2)
    assert len(queue.places) == 2 and len(queue) == 2                       # full, but not grown yet
    assert queue.dequeue() == 1
    queue.enqueue(3)                                                        # wraps to place 0
    assert queue.places == [3, 2] and queue.front == 1 and len(queue.places) == 2
    queue.enqueue(4)                                                        # full: grows, and keeps the order
    assert len(queue.places) == 4 and [queue.dequeue() for _ in range(3)] == [2, 3, 4] and queue.is_empty()
    for number in range(50):                                                # O-049: many times around
        queue.enqueue(number)
        assert queue.dequeue() == number
    assert len(queue.places) == 4 and queue.places == [None] * 4            # nothing is kept alive


# ---- stack ----

def test_o051_to_o058_stack():
    stack = Stack()
    for action in (stack.pop, stack.peek):
        with pytest.raises(IndexError):
            action()
    for size, value in enumerate(["a", "b", "b"], 1):
        stack.push(value)
        assert len(stack) == size and stack.peek() == value
    assert [stack.pop(), stack.pop(), len(stack), stack.pop(), stack.is_empty()] == ["b", "b", 1, "a", True]


# ---- graph ----

def test_o059_to_o068_graph():
    assert len(Graph(0)) == 0 and len(Graph(0).reversed()) == 0
    graph = Graph(3)
    graph.add_edge(0, 1, 5, 0)
    graph.add_edge(0, 1, 7, 1)          # a second road between the same junctions is kept
    graph.add_edge(1, 1, 3, 2)          # a loop
    graph.add_edge(2, 0, 0, 3)          # length 0 is allowed
    assert sorted(graph.neighbours(0)) == [(1, 5, 0), (1, 7, 1)] and list(graph.neighbours(1)) == [(1, 3, 2)]
    turned = graph.reversed()
    assert sorted(turned.neighbours(1)) == [(0, 5, 0), (0, 7, 1), (1, 3, 2)] and list(turned.neighbours(0)) == [(2, 0, 3)]
    assert list(turned.neighbours(2)) == []
    for start, end in [(-1, 0), (0, -1), (3, 0), (0, 3)]:
        with pytest.raises(IndexError):
            graph.add_edge(start, end, 1, 9)
    with pytest.raises(ValueError):
        graph.add_edge(0, 1, -1, 9)                                         # P-017
    assert sum(len(list(graph.neighbours(v))) for v in range(3)) == 4       # the refused roads left nothing


def roads(size, *edges):
    graph = Graph(size)
    for number, (start, end, metres) in enumerate(edges):
        graph.add_edge(start, end, metres, number)
    return graph


# ---- BFS ----

@pytest.mark.parametrize("graph, start, reached", [
    pytest.param(roads(1), 0, [True], id="P-001 one junction"),
    pytest.param(roads(4, (0, 1, 1), (1, 2, 1), (2, 3, 1)), 1, [False, True, True, True], id="P-002 line"),
    pytest.param(roads(5, (0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 4, 1)), 0, [True] * 5, id="P-003 branches"),
    pytest.param(roads(3, (0, 1, 1), (1, 2, 1), (2, 0, 1)), 2, [True] * 3, id="P-004 circle"),
    pytest.param(roads(4, (0, 1, 1), (2, 3, 1)), 0, [True, True, False, False], id="P-005 P-006 two pieces"),
    pytest.param(roads(4, (0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 3, 1)), 0, [True] * 4, id="P-007 two equal ways")])
def test_bfs(graph, start, reached):
    assert reachable_from(graph, start) == reached


@pytest.mark.parametrize("search", [reachable_from, lambda graph, start: shortest_distances(graph, start)])
def test_p008_p019_start_that_does_not_exist(search):
    with pytest.raises(IndexError):
        search(roads(2, (0, 1, 1)), 2)


# ---- Dijkstra ----

@pytest.mark.parametrize("graph, start, expected", [
    pytest.param(roads(3, (0, 1, 4), (1, 2, 3), (0, 2, 9)), 0, [0, 4, 7], id="P-009 P-011 the longer way is shorter"),
    pytest.param(roads(4, (0, 1, 1), (1, 2, 2), (2, 3, 3)), 0, [0, 1, 3, 6], id="P-010 line"),
    pytest.param(roads(4, (0, 1, 2), (0, 2, 2), (1, 3, 2), (2, 3, 2)), 0, [0, 2, 2, 4], id="P-012 equal ways"),
    pytest.param(roads(3, (0, 1, 1)), 0, [0, 1, INFINITY], id="P-013 P-014 not reachable"),
    pytest.param(roads(2, (0, 1, 1)), 1, [INFINITY, 0], id="P-015 one-way road"),
    pytest.param(roads(3, (0, 1, 0), (1, 2, 0)), 0, [0, 0, 0], id="P-016 length 0")])
def test_dijkstra(graph, start, expected):
    distances, previous, visited = shortest_distances(graph, start)
    assert distances == expected and visited == sum(distance < INFINITY for distance in expected)
    assert previous[start] is None


@pytest.mark.parametrize("radius, expected", [
    (0, [0, INFINITY, INFINITY]), (3, [0, INFINITY, INFINITY]), (4, [0, 4, INFINITY]), (6, [0, 4, INFINITY]), (7, [0, 4, 7]),
    (10 ** 9, [0, 4, 7])], ids=["P-030 zero", "P-029 just outside", "P-028 exactly", "between", "P-027 all", "P-032 huge"])
def test_radius(radius, expected):
    assert shortest_distances(roads(3, (0, 1, 4), (1, 2, 3)), 0, radius=radius)[0] == expected


def test_p034_to_p039_pruning_and_early_stop():
    # 0 is the driver, 3 is UET. The way through 1 has a detour of 2, and through 2 of 10.
    graph = roads(5, (0, 3, 10), (0, 1, 5), (1, 3, 7), (0, 2, 9), (2, 3, 11), (2, 4, 1), (4, 3, 12))
    to_uet = shortest_distances(graph.reversed(), 3)[0]
    assert to_uet == [10, 7, 11, 0, 12]
    for limit, settled in [(1, [0, 1, 2, 3]), (9, [0, 1, 2, 3]), (10, [0, 1, 2, 3, 4])]:
        distances = shortest_distances(graph, 0, to_uet=to_uet, detour_limit=limit)[0]
        assert [v for v in range(5) if distances[v] < INFINITY] == settled                  # 4 is only behind 2
    wanted = [False, True, False, False, False]
    distances, _, visited = shortest_distances(graph, 0, wanted=wanted)
    assert distances[1] == 5 and visited == 2                                               # it stops right there
    assert shortest_distances(graph, 0, wanted=[False] * 5)[2] == 5                         # nobody wanted: a full search
    assert shortest_distances(graph, 0, wanted=[True] * 5)[2] == 5
    assert (count_true(None), count_true([]), count_true([True, False, True])) == (0, 0, 2)


def test_p042_to_p048_paths():
    graph = roads(5, (0, 1, 4), (1, 2, 3), (0, 2, 9), (3, 2, 1))
    previous = shortest_distances(graph, 0)[1]
    assert build_path(previous, 1) == [0] and build_path(previous, 2) == [0, 1]             # P-042, P-043
    assert build_path(previous, 0) == [] and build_path(previous, 3) == [] == build_path(previous, 4)   # P-045, P-047
    back = shortest_distances(graph.reversed(), 2)[1]
    assert build_path(back, 0) == [1, 0]                                                    # P-044: from UET backwards
    with pytest.raises(IndexError):
        build_path(previous, 5)                                                             # P-020, P-046


# ---- haversine ----

def test_p049_to_p057_haversine():
    assert haversine_metres(31.5, 74.3, 31.5, 74.3) == 0                                     # P-049, P-052
    degree = 2 * math.pi * EARTH_RADIUS_METRES / 360
    assert haversine_metres(0, 0, 1, 0) == pytest.approx(degree)                             # P-053
    assert haversine_metres(0, 179.5, 0, -179.5) == pytest.approx(degree)                    # P-054: over the date line
    assert haversine_metres(90, 0, -90, 0) == pytest.approx(180 * degree)                    # pole to pole
    assert haversine_metres(0, 0, 0, 180) == pytest.approx(180 * degree)
    assert haversine_metres(60, 0, 60, 1) == pytest.approx(degree / 2, rel=1e-3)
    assert haversine_metres(31.5, 74.3, 31.5 + 1e-8, 74.3) == pytest.approx(degree * 1e-8, rel=1e-3)   # P-057: 1 mm
    lahore_islamabad = haversine_metres(31.5497, 74.3436, 33.6844, 73.0479)
    assert 265_000 < lahore_islamabad < 270_000                                              # P-051


# ---- merge sort and binary search ----

@pytest.mark.parametrize("values", [
    pytest.param([], id="P-058"), pytest.param([1], id="P-059"), pytest.param(list(range(50)), id="P-060"),
    pytest.param(list(range(50, 0, -1)), id="P-061"), pytest.param([2, 1, 2, 1, 2], id="P-062"),
    pytest.param([-3, 5, -10, 0], id="P-063"),
    pytest.param([random.Random(7).randrange(10 ** 6) for _ in range(20_000)], id="P-064")])
def test_merge_sort(values):
    before = list(values)
    assert merge_sort(values, lambda value: value) == sorted(values)
    assert values == before                                                                  # the input stays as it was


def test_p065_stable_and_merge_alone():
    items = [("b", 1), ("a", 2), ("b", 3), ("a", 4)]
    assert merge_sort(items, lambda item: item[0]) == [("a", 2), ("a", 4), ("b", 1), ("b", 3)]
    part = [9, 1, 4, 2, 3, 0]
    merge(part, lambda value: value, 1, 2, 4)
    assert part == [9, 1, 2, 3, 4, 0]                                                        # only places 1 to 4 change


@pytest.mark.parametrize("items, limit, expected", [
    pytest.param([], 5, 0, id="P-066"), pytest.param([5], 5, 1, id="P-067"), pytest.param([5], 4, 0, id="P-067 below"),
    pytest.param([1, 3, 5], 1, 1, id="P-068"), pytest.param([1, 3, 5], 5, 3, id="P-069"),
    pytest.param([1, 3, 5], 3, 2, id="P-070"), pytest.param([1, 3, 5], 4, 2, id="P-071"),
    pytest.param([1, 3, 3, 3, 5], 3, 4, id="P-072"), pytest.param(range(10 ** 7), 1234567, 1234568, id="P-073"),
    pytest.param([1, 3, 5], INFINITY, 3, id="all"), pytest.param([1, 3, 5], -INFINITY, 0, id="none")])
def test_count_up_to(items, limit, expected):
    assert count_up_to(items, limit, lambda value: value) == expected


def test_p073_binary_search_needs_few_steps():
    looked = []
    count_up_to(range(10 ** 6), 777_777, lambda value: looked.append(value) or value)
    assert len(looked) <= 20                                                                 # log2 of a million


def test_o020_the_smallest_can_be_read_without_removing_it():
    heap = MinHeap()
    for key in (3, 1, 2):
        heap.push(key, None)
    assert heap.items[0][0] == 1 and len(heap) == 3
