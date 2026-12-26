"""Dijkstra shortest paths. Run it on graph.reversed() from UET for reverse Dijkstra.

Textbook: section 22.3 (DIJKSTRA), 22.1 (RELAX) and 20.2 (PRINT-PATH). One difference: the book lowers
a key inside the queue (DECREASE-KEY). We push a second entry and skip the old one when it comes out.
The limits (radius, detour_limit, wanted) are our own additions for the variants C1, C2 and D.
"""
from backend.core.graph import Graph
from backend.core.min_heap import MinHeap
from backend.core.stack import Stack

INFINITY = float("inf")


def shortest_distances(graph: Graph, source: int, radius: float = INFINITY, to_uet: list | None = None,
                       detour_limit: float = INFINITY, wanted: list[bool] | None = None) -> tuple[list, list, int]:
    """Return (distances, previous, visited_count). O((V + E) log V) for a full search.

    distances[v] is the shortest distance in whole metres, or infinity if v was not settled.
    previous[v] is the pair (junction, road) from which v was reached, or None.
    visited_count counts settled junctions once. Skipped old heap entries do not count.

    Optional limits, each of which only leaves out work that cannot give a match:
    radius        stop when the heap gives a distance above it (C1)
    to_uet, detour_limit
                  do not continue through a junction whose own detour is above the limit (C2)
    wanted        True/False per junction: stop when every wanted junction is settled (D)
    """
    distances = [INFINITY] * len(graph)      # final distances, filled in when a junction is settled
    best = [INFINITY] * len(graph)           # best distance seen so far; it can still improve
    settled = [False] * len(graph)
    previous = [None] * len(graph)
    visited_count = 0
    missing = count_true(wanted)
    best[source] = 0
    heap = MinHeap()
    heap.push(0, source)
    while not heap.is_empty():
        distance, vertex = heap.pop_min()
        if settled[vertex]:                  # an old entry: a shorter one came out earlier
            continue
        if distance > radius:                # everything still in the heap is at least this far
            break
        settled[vertex] = True
        distances[vertex] = distance
        visited_count += 1
        if wanted is not None and wanted[vertex]:
            missing -= 1
            if missing == 0:
                break
        if to_uet is not None and distance + to_uet[vertex] - to_uet[source] > detour_limit:
            continue                         # every home reached through here has at least this detour
        for neighbour, metres, road in graph.neighbours(vertex):
            through_here = distance + metres
            if through_here < best[neighbour]:        # relax the road
                best[neighbour] = through_here
                previous[neighbour] = (vertex, road)
                heap.push(through_here, neighbour)
    return distances, previous, visited_count


def count_true(marks: list[bool] | None) -> int:
    """How many junctions are marked. O(V)."""
    count = 0
    if marks is not None:
        for mark in marks:
            if mark:
                count += 1
    return count


def build_path(previous: list, target: int) -> list[int]:
    """Follow previous back from target and return the roads used, in travel order. O(roads used).

    The result is a list of road numbers. It is empty when target is the start itself, and also when
    target was never reached, so check its distance first.
    """
    backwards = Stack()
    vertex = target
    while previous[vertex] is not None:
        vertex, road = previous[vertex]
        backwards.push(road)                 # we walk from the target to the start
    path = []
    while not backwards.is_empty():
        path.append(backwards.pop())         # the last road pushed is the first road of the trip
    return path
