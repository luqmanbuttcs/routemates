"""Breadth-first search.

Textbook: section 20.2 (BFS). The book also stores a colour, a distance and a parent for each vertex.
RouteMates only asks "reached or not", so one True/False per junction replaces the colours.
"""
from backend.core.circular_queue import CircularQueue
from backend.core.graph import Graph


def reachable_from(graph: Graph, source: int) -> list[bool]:
    """Return a list of True/False per junction. On the reversed graph from UET: who can reach UET. O(V + E)."""
    reached = [False] * len(graph)
    reached[source] = True
    waiting = CircularQueue()
    waiting.enqueue(source)
    while not waiting.is_empty():
        vertex = waiting.dequeue()
        for neighbour, _, _ in graph.neighbours(vertex):
            if not reached[neighbour]:
                reached[neighbour] = True        # marked when it joins the queue, so it joins only once
                waiting.enqueue(neighbour)
    return reached
