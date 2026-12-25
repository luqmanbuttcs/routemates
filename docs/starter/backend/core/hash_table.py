"""Hash table with chaining: students, place names and grid squares."""


class HashTable:
    """Each bucket is a LinkedList of (key, value) entries."""

    def __init__(self, capacity=16):
        """Create the empty buckets."""
        raise NotImplementedError("Phase 6")

    def put(self, key, value):
        """Insert, or replace the value of an existing key. O(1) on average."""
        raise NotImplementedError("Phase 6")

    def get(self, key, default=None):
        """Return the value for key, or default. O(1) on average."""
        raise NotImplementedError("Phase 6")

    def remove(self, key):
        """Delete key and return its value; raise KeyError if missing."""
        raise NotImplementedError("Phase 6")

    def items(self):
        """Yield every (key, value) pair."""
        raise NotImplementedError("Phase 6")

    def __len__(self):
        """Return the number of keys."""
        raise NotImplementedError("Phase 6")
