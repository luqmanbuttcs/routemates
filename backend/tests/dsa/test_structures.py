"""Tests for the six hand-written data structures."""
import random

import pytest

from backend.core.circular_queue import CircularQueue
from backend.core.graph import Graph
from backend.core.hash_table import HashTable
from backend.core.linked_list import LinkedList
from backend.core.min_heap import MinHeap
from backend.core.stack import Stack


# ---- linked list ----

def make_list(values):
    linked = LinkedList()
    for value in reversed(values):   # add_first puts the newest value at the head
        linked.add_first(value)
    return linked


def test_list_empty():
    linked = LinkedList()
    assert len(linked) == 0
    assert list(linked) == []
    assert linked.find(lambda value: True) is None


def test_list_add_first_puts_newest_at_head():
    linked = LinkedList()
    linked.add_first("a")
    linked.add_first("b")
    assert list(linked) == ["b", "a"]
    assert len(linked) == 2


@pytest.mark.parametrize("gone, left", [(1, [2, 3]), (2, [1, 3]), (3, [1, 2])])
def test_list_remove_first_middle_last(gone, left):
    linked = make_list([1, 2, 3])
    linked.remove(lambda value: value == gone)
    assert list(linked) == left
    assert len(linked) == 2


def test_list_remove_only_node_then_add_again():
    linked = make_list([1])
    linked.remove(lambda value: value == 1)
    assert list(linked) == []
    linked.add_first(5)
    assert list(linked) == [5]


def test_list_remove_takes_only_the_first_of_equal_values():
    linked = make_list([7, 7, 8])
    linked.remove(lambda value: value == 7)
    assert list(linked) == [7, 8]


def test_list_find():
    linked = make_list([(1, "a"), (2, "b")])
    assert linked.find(lambda pair: pair[0] == 2) == (2, "b")
    assert linked.find(lambda pair: pair[0] == 9) is None


# ---- stack ----

def test_stack_last_in_first_out():
    stack = Stack()
    for value in [1, 2, 3]:
        stack.push(value)
    assert stack.peek() == 3
    assert len(stack) == 3          # peek does not remove
    assert [stack.pop(), stack.pop(), stack.pop()] == [3, 2, 1]
    assert stack.is_empty()


def test_stack_pop_when_empty():
    with pytest.raises(IndexError):
        Stack().pop()


def test_stack_works_again_after_it_was_empty():
    stack = Stack()
    stack.push("a")
    stack.pop()
    stack.push("b")
    assert stack.pop() == "b"


# ---- circular queue ----

def test_queue_first_in_first_out():
    queue = CircularQueue()
    for value in ["a", "b", "c"]:
        queue.enqueue(value)
    assert len(queue) == 3
    assert [queue.dequeue(), queue.dequeue(), queue.dequeue()] == ["a", "b", "c"]
    assert queue.is_empty()


def test_queue_dequeue_when_empty():
    with pytest.raises(IndexError):
        CircularQueue().dequeue()


def test_queue_order_after_wrapping_around():
    queue = CircularQueue(4)
    for value in [1, 2, 3]:
        queue.enqueue(value)
    queue.dequeue()
    queue.dequeue()
    for value in [4, 5, 6]:          # these pass the end of the array
        queue.enqueue(value)
    assert [queue.dequeue() for _ in range(4)] == [3, 4, 5, 6]


def test_queue_order_when_it_grows_after_wrapping():
    queue = CircularQueue(2)
    queue.enqueue(1)
    queue.enqueue(2)
    queue.dequeue()
    for value in range(3, 40):
        queue.enqueue(value)
    assert [queue.dequeue() for _ in range(len(queue))] == list(range(2, 40))


# ---- hash table ----

def test_table_put_get_replace():
    table = HashTable()
    table.put("2025-CS-901", "Ali")
    table.put("2025-CS-901", "Ali Raza")      # same key: the value is replaced
    assert table.get("2025-CS-901") == "Ali Raza"
    assert len(table) == 1
    assert table.get("missing") is None
    assert table.get("missing", 0) == 0


def test_table_with_one_bucket_still_works():
    table = HashTable(1)                       # every key collides at first
    for number in range(20):
        table.put(f"key{number}", number)
    assert [table.get(f"key{number}") for number in range(20)] == list(range(20))


def test_table_remove():
    table = HashTable(2)
    for number in range(6):
        table.put(number, number * 10)
    assert table.remove(3) == 30
    assert table.get(3) is None
    assert len(table) == 5
    with pytest.raises(KeyError):
        table.remove(3)


def test_table_uses_text_numbers_and_grid_cells_as_keys():
    table = HashTable()
    table.put("Johar Town", 1)
    table.put(5793000612, 2)                   # an OpenStreetMap id
    table.put((-3, 7), 3)                      # a grid cell
    table.put((7, -3), 4)                      # the other way round is a different cell
    assert table.get("Johar Town") == 1
    assert table.get(5793000612) == 2
    assert table.get((-3, 7)) == 3
    assert table.get((7, -3)) == 4


def test_table_many_keys_against_a_dict():
    random.seed(1)
    table = HashTable()
    expected = {}
    for _ in range(3000):
        key = random.randrange(800)
        if key in expected and random.random() < 0.4:
            assert table.remove(key) == expected.pop(key)
        else:
            value = random.random()
            table.put(key, value)
            expected[key] = value
    assert len(table) == len(expected)
    assert dict(table.items()) == expected


# ---- min-heap ----

def test_heap_empty_and_single():
    heap = MinHeap()
    assert heap.is_empty()
    with pytest.raises(IndexError):
        heap.pop_min()
    heap.push(5, "five")
    assert len(heap) == 1
    assert heap.pop_min() == (5, "five")
    assert heap.is_empty()


def test_heap_equal_keys_and_values_that_cannot_be_compared():
    heap = MinHeap()
    heap.push(1, object())
    heap.push(1, object())                     # only the keys may be compared
    heap.push(0, "first")
    assert heap.pop_min() == (0, "first")
    assert heap.pop_min()[0] == 1
    assert heap.pop_min()[0] == 1


def test_heap_1000_random_values_come_out_in_order():
    random.seed(2)
    keys = [random.randrange(500) for _ in range(1000)]
    heap = MinHeap()
    for key in keys:
        heap.push(key, None)
    assert [heap.pop_min()[0] for _ in keys] == sorted(keys)


def test_heap_push_and_pop_mixed():
    heap = MinHeap()
    heap.push(4, "d")
    heap.push(2, "b")
    assert heap.pop_min() == (2, "b")
    heap.push(1, "a")
    heap.push(3, "c")
    assert [heap.pop_min()[1] for _ in range(3)] == ["a", "c", "d"]


# ---- graph ----

def test_graph_one_way_road_and_its_reverse():
    graph = Graph(3)
    graph.add_edge(0, 1, 50, 7)
    assert len(graph) == 3
    assert list(graph.neighbours(0)) == [(1, 50, 7)]
    assert list(graph.neighbours(1)) == []
    turned = graph.reversed()
    assert list(turned.neighbours(1)) == [(0, 50, 7)]
    assert list(turned.neighbours(0)) == []
    assert list(graph.neighbours(0)) == [(1, 50, 7)]   # the original did not change


def test_graph_keeps_two_roads_between_the_same_junctions():
    graph = Graph(2)
    graph.add_edge(0, 1, 50, 0)
    graph.add_edge(0, 1, 40, 1)
    assert sorted(graph.neighbours(0)) == [(1, 40, 1), (1, 50, 0)]


def test_empty_graph():
    assert len(Graph(0)) == 0
    assert len(Graph(0).reversed()) == 0


# ---- wrong input ----

def test_structures_refuse_wrong_input():
    with pytest.raises(ValueError):
        CircularQueue(0)
    with pytest.raises(ValueError):
        HashTable(0)
    with pytest.raises(TypeError):
        HashTable().put(1.5, "a decimal number is not a key")
    with pytest.raises(IndexError):
        Stack().peek()
    with pytest.raises(IndexError):
        Graph(2).add_edge(0, 2, 5, 0)          # junction 2 does not exist
    with pytest.raises(IndexError):
        Graph(2).add_edge(-1, 0, 5, 0)         # Python would read -1 as the last junction
    with pytest.raises(ValueError):
        Graph(2).add_edge(0, 1, -5, 0)


def test_list_remove_says_whether_it_removed():
    linked = make_list([1, 2])
    assert linked.remove(lambda value: value == 9) is False
    assert linked.remove(lambda value: value == 2) is True
    assert len(linked) == 1
