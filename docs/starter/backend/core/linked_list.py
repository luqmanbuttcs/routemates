"""Singly linked list: the roads of one junction, or the entries of one hash bucket."""


class LinkedList:
    """Nodes joined by next pointers."""

    def __init__(self):
        """Start with an empty list."""
        raise NotImplementedError("Phase 6")

    def add_first(self, value):
        """Add at the head. O(1)."""
        raise NotImplementedError("Phase 6")

    def remove(self, matches):
        """Remove the first value for which matches(value) is true. O(n)."""
        raise NotImplementedError("Phase 6")

    def find(self, matches):
        """Return the first value for which matches(value) is true, else None. O(n)."""
        raise NotImplementedError("Phase 6")

    def __iter__(self):
        """Yield each value from head to tail."""
        raise NotImplementedError("Phase 6")

    def __len__(self):
        """Return the number of values."""
        raise NotImplementedError("Phase 6")
