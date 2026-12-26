"""Circular queue: the junctions that wait for their turn in BFS.

Textbook: section 10.1 (ENQUEUE, DEQUEUE). The book wraps from the last place to the first with an if;
the remainder (%) does the same. We store the front and a count instead of head and tail, because then
"empty" (count 0) and "full" (count = size) can never look alike.
"""
from typing import Any


class CircularQueue:
    """First in, first out, on a fixed array that wraps around and grows when full."""

    def __init__(self, capacity: int = 16):
        """Create the empty array. O(capacity)."""
        if capacity < 1:
            raise ValueError("A queue needs at least one place")
        self.places = [None] * capacity
        self.front = 0
        self.count = 0

    def enqueue(self, value: Any) -> None:
        """Add at the back. O(1) amortised: only a full array has to be copied."""
        if self.count == len(self.places):
            self.grow()
        back = (self.front + self.count) % len(self.places)
        self.places[back] = value
        self.count += 1

    def dequeue(self) -> Any:
        """Remove and return the front value; raise IndexError if empty. O(1)."""
        if self.is_empty():
            raise IndexError("The queue is empty")
        value = self.places[self.front]
        self.places[self.front] = None
        self.front = (self.front + 1) % len(self.places)
        self.count -= 1
        return value

    def grow(self) -> None:
        """Move the values, in queue order, to an array of double size. O(n)."""
        bigger = [None] * (2 * len(self.places))
        for position in range(self.count):
            bigger[position] = self.places[(self.front + position) % len(self.places)]
        self.places = bigger
        self.front = 0

    def is_empty(self) -> bool:
        """Return True when nothing is waiting. O(1)."""
        return self.count == 0

    def __len__(self) -> int:
        """Return the number of waiting values. O(1)."""
        return self.count
