"""Circular queue: ride requests, and junctions waiting in BFS."""


class CircularQueue:
    """First in, first out, on a fixed array that wraps around and grows when full."""

    def __init__(self, capacity=16):
        """Create the empty array."""
        raise NotImplementedError("Phase 6")

    def enqueue(self, value):
        """Add at the back. O(1) amortised."""
        raise NotImplementedError("Phase 6")

    def dequeue(self):
        """Remove and return the front value; raise IndexError if empty. O(1)."""
        raise NotImplementedError("Phase 6")

    def is_empty(self):
        """Return True when nothing is waiting."""
        raise NotImplementedError("Phase 6")

    def __len__(self):
        """Return the number of waiting values."""
        raise NotImplementedError("Phase 6")
