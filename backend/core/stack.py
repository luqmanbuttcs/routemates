"""Stack: turns a route around, because Dijkstra finds its roads from the end to the start.

Textbook: section 10.1 (PUSH, POP). The book uses an array of fixed size. Here the values are kept in
our linked list with the top at the head, so the stack never overflows and both operations stay O(1).
"""
from typing import Any

from backend.core.linked_list import LinkedList


class Stack:
    """Last in, first out."""

    def __init__(self):
        """Start with an empty stack. O(1)."""
        self.values = LinkedList()

    def push(self, value: Any) -> None:
        """Put a value on top. O(1)."""
        self.values.add_first(value)

    def pop(self) -> Any:
        """Remove and return the top value; raise IndexError if empty. O(1)."""
        top = self.peek()
        self.values.remove(lambda value: True)   # the first node always matches, so this is one step
        return top

    def peek(self) -> Any:
        """Return the top value without removing it; raise IndexError if empty. O(1)."""
        if self.is_empty():
            raise IndexError("The stack is empty")
        return self.values.head.value

    def is_empty(self) -> bool:
        """Return True when nothing is stored. O(1)."""
        return len(self.values) == 0

    def __len__(self) -> int:
        """Return the number of values. O(1)."""
        return len(self.values)
