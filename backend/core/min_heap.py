"""Binary min-heap: the priority queue inside every Dijkstra search.

Textbook: sections 6.1, 6.2 and 6.5. The book shows a max-heap, so the comparisons are turned around.
Its arrays start at 1 and ours at 0: the children of i are 2i + 1 and 2i + 2, the parent is (i - 1) // 2.
"""
from typing import Any


class MinHeap:
    """A nearly complete binary tree in an array. No parent has a larger key than its children."""

    def __init__(self):
        """Start with an empty heap. O(1)."""
        self.items: list[tuple[float, Any]] = []          # each item is a (key, value) pair

    def push(self, key: float, value: Any) -> None:
        """Add an item at the end and let it rise. O(log n)."""
        self.items.append((key, value))
        self.move_up(len(self.items) - 1)

    def pop_min(self) -> tuple[float, Any]:
        """Remove and return the (key, value) with the smallest key. O(log n).

        The last item takes the place of the root and sinks. Raises IndexError if empty.
        """
        if self.is_empty():
            raise IndexError("The heap is empty")
        smallest = self.items[0]
        last = self.items.pop()          # removes the end of the array, O(1)
        if not self.is_empty():
            self.items[0] = last
            self.move_down(0)
        return smallest

    def move_up(self, position: int) -> None:
        """Swap with the parent while the parent's key is larger. O(log n)."""
        while position > 0:
            parent = (position - 1) // 2
            if self.items[parent][0] <= self.items[position][0]:
                return
            self.swap(parent, position)
            position = parent

    def move_down(self, position: int) -> None:
        """Swap with the smaller child while that child's key is smaller (heapify). O(log n)."""
        while True:
            smallest = position
            for child in (2 * position + 1, 2 * position + 2):
                if child < len(self.items) and self.items[child][0] < self.items[smallest][0]:
                    smallest = child
            if smallest == position:
                return
            self.swap(position, smallest)
            position = smallest

    def swap(self, first: int, second: int) -> None:
        """Exchange two items. O(1)."""
        self.items[first], self.items[second] = self.items[second], self.items[first]

    def is_empty(self) -> bool:
        """Return True when nothing is left. O(1)."""
        return len(self.items) == 0

    def __len__(self) -> int:
        """Return the number of items. O(1)."""
        return len(self.items)
