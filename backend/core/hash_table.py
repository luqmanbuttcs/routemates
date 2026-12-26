"""Hash table with chaining: finds a junction by its id, an area by its name and a cell of the grid.

Textbook: section 11.2 (CHAINED-HASH-INSERT, SEARCH, DELETE) and the division method of section 11.3.
"""
from typing import Any, Iterator

from backend.core.linked_list import LinkedList

MULTIPLIER = 31
Key = str | int | tuple          # what may be used as a key
LARGE_PRIME = 2_147_483_647      # keeps the number small while a text is being read
MAX_LOAD = 2                     # average chain length that makes the table grow


def key_to_number(key: Key) -> int:
    """Turn a text, a whole number or a tuple of these into a whole number of 0 or more.

    Every character changes the result, and so does its place: "ab" and "ba" differ. O(length).
    """
    if isinstance(key, int):
        return key % LARGE_PRIME                     # in Python this is never negative
    number = 7
    if isinstance(key, str):
        for character in key:
            number = (number * MULTIPLIER + ord(character)) % LARGE_PRIME
        return number
    if isinstance(key, tuple):
        for part in key:
            number = (number * MULTIPLIER + key_to_number(part)) % LARGE_PRIME
        return number
    raise TypeError("A key must be a text, a whole number or a tuple of these")


class Entry:
    """A key with its value. The value can be replaced."""

    def __init__(self, key: Key, value: Any):
        self.key = key
        self.value = value


class HashTable:
    """Each bucket is a LinkedList of entries."""

    def __init__(self, capacity: int = 16):
        """Create the empty buckets. O(capacity)."""
        if capacity < 1:
            raise ValueError("A hash table needs at least one bucket")
        self.buckets = self.empty_buckets(capacity)
        self.size = 0

    def empty_buckets(self, how_many: int) -> list[LinkedList]:
        """Return a list with this many empty chains."""
        buckets = []
        for _ in range(how_many):
            buckets.append(LinkedList())
        return buckets

    def bucket(self, key: Key) -> LinkedList:
        """The chain in which this key belongs: h(k) = k mod m."""
        return self.buckets[key_to_number(key) % len(self.buckets)]

    def put(self, key: Key, value: Any) -> None:
        """Insert, or replace the value of an existing key. O(1) on average, O(n) at worst."""
        chain = self.bucket(key)
        entry = chain.find(lambda item: item.key == key)
        if entry is not None:
            entry.value = value
            return
        chain.add_first(Entry(key, value))
        self.size += 1
        if self.size > MAX_LOAD * len(self.buckets):
            self.grow()

    def get(self, key: Key, default: Any = None) -> Any:
        """Return the value for key, or default. O(1) on average, O(n) at worst."""
        entry = self.bucket(key).find(lambda item: item.key == key)
        return default if entry is None else entry.value

    def remove(self, key: Key) -> Any:
        """Delete key and return its value; raise KeyError if missing. O(1) on average."""
        chain = self.bucket(key)
        entry = chain.find(lambda item: item.key == key)
        if entry is None:
            raise KeyError(key)
        chain.remove(lambda item: item is entry)
        self.size -= 1
        return entry.value

    def grow(self) -> None:
        """Double the buckets and place every entry again, because m changed in k mod m. O(n)."""
        old_buckets = self.buckets
        self.buckets = self.empty_buckets(2 * len(old_buckets))
        for chain in old_buckets:
            for entry in chain:
                self.bucket(entry.key).add_first(entry)

    def items(self) -> Iterator[tuple[Key, Any]]:
        """Yield every (key, value) pair, in no special order. O(n + buckets)."""
        for chain in self.buckets:
            for entry in chain:
                yield entry.key, entry.value

    def __len__(self) -> int:
        """Return the number of keys. O(1)."""
        return self.size
