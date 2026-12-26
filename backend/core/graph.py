"""Weighted directed graph: junctions and roads.

Textbook: section 20.1 (adjacency lists; the transpose is exercise 20.1-3).
"""
from typing import Iterator

from backend.core.linked_list import LinkedList


class Graph:
    """Adjacency list: one LinkedList of (neighbour, metres, road) per junction. O(V + E) space."""

    def __init__(self, vertex_count: int):
        """Create vertex_count junctions with no roads. O(V)."""
        self.roads_from: list[LinkedList] = []
        for _ in range(vertex_count):
            self.roads_from.append(LinkedList())

    def add_edge(self, start: int, end: int, metres: int, road: int) -> None:
        """Add a one-way road. O(1). A two-way road is two edges.

        road is its row number in edges.csv, so that the map can draw the road that was used.
        """
        if not (0 <= start < len(self) and 0 <= end < len(self)):
            raise IndexError("A road must join two junctions of this graph")
        if metres < 0:
            raise ValueError("A road cannot have a negative length")   # Dijkstra depends on this
        self.roads_from[start].add_first((end, metres, road))

    def neighbours(self, vertex: int) -> Iterator[tuple[int, int, int]]:
        """Yield (neighbour, metres, road) for each road leaving vertex. O(roads of vertex)."""
        return iter(self.roads_from[vertex])

    def reversed(self) -> "Graph":
        """Return a new Graph with every road turned around. O(V + E)."""
        turned = Graph(len(self))
        for start in range(len(self)):
            for end, metres, road in self.neighbours(start):
                turned.add_edge(end, start, metres, road)
        return turned

    def __len__(self) -> int:
        """Return the number of junctions. O(1)."""
        return len(self.roads_from)
