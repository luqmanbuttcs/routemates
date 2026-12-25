"""Binary min-heap: the priority queue inside every Dijkstra search."""


class MinHeap:
    """Smallest key is always at the root."""

    def __init__(self):
        """Start with an empty heap."""
        raise NotImplementedError("Phase 6")

    def push(self, key, value):
        """Add an item. O(log n)."""
        raise NotImplementedError("Phase 6")

    def pop_min(self):
        """Remove and return the (key, value) with the smallest key. O(log n)."""
        raise NotImplementedError("Phase 6")

    def is_empty(self):
        """Return True when nothing is left."""
        raise NotImplementedError("Phase 6")

    def __len__(self):
        """Return the number of items."""
        raise NotImplementedError("Phase 6")
