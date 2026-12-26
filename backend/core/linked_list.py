"""Singly linked list: the roads of one junction, or the entries of one hash bucket.

Textbook: section 10.2 (LIST-SEARCH, LIST-PREPEND, LIST-DELETE).
"""
from typing import Any, Callable, Iterator


class Node:
    """One value and a reference to the next node."""

    def __init__(self, value: Any, next_node: "Node | None"):
        self.value = value
        self.next = next_node


class LinkedList:
    """Nodes joined by next references. Only the head is stored."""

    def __init__(self):
        """Start with an empty list. O(1)."""
        self.head: Node | None = None
        self.size = 0

    def add_first(self, value: Any) -> None:
        """Add at the head: the new node points to the old head. O(1)."""
        self.head = Node(value, self.head)
        self.size += 1

    def remove(self, matches: Callable[[Any], bool]) -> bool:
        """Remove the first value for which matches(value) is true. O(n).

        Returns True if a value was removed, and False if nothing matched.
        """
        before = None
        current = self.head
        while current is not None and not matches(current.value):
            before = current
            current = current.next
        if current is None:
            return False
        if before is None:               # the head itself goes, so there is no node before it
            self.head = current.next
        else:                            # jump over the removed node
            before.next = current.next
        self.size -= 1
        return True

    def find(self, matches: Callable[[Any], bool]) -> Any:
        """Return the first value for which matches(value) is true, else None. O(n)."""
        current = self.head
        while current is not None:
            if matches(current.value):
                return current.value
            current = current.next
        return None

    def __iter__(self) -> Iterator[Any]:
        """Yield each value from head to tail. O(n) for the whole list."""
        current = self.head
        while current is not None:
            yield current.value
            current = current.next

    def __len__(self) -> int:
        """Return the number of values. O(1), because the size is counted along the way."""
        return self.size
