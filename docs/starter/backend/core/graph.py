"""Weighted directed graph: junctions and roads."""


class Graph:
    """Adjacency list: one LinkedList of (neighbour, metres, road) per junction."""

    def __init__(self, vertex_count):
        """Create vertex_count junctions with no roads."""
        raise NotImplementedError("Phase 6")

    def add_edge(self, start, end, metres, road):
        """Add a one-way road. O(1). A two-way road is two edges.

        road is its row number in edges.csv, so that the map can draw the road that was used.
        """
        raise NotImplementedError("Phase 6")

    def neighbours(self, vertex):
        """Yield (neighbour, metres, road) for each road leaving vertex."""
        raise NotImplementedError("Phase 6")

    def reversed(self):
        """Return a new Graph with every road turned around."""
        raise NotImplementedError("Phase 6")

    def __len__(self):
        """Return the number of junctions."""
        raise NotImplementedError("Phase 6")
