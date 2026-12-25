"""Stack: undo history."""


class Stack:
    """Last in, first out."""

    def __init__(self):
        """Start with an empty stack."""
        raise NotImplementedError("Phase 6")

    def push(self, value):
        """Put a value on top. O(1)."""
        raise NotImplementedError("Phase 6")

    def pop(self):
        """Remove and return the top value; raise IndexError if empty. O(1)."""
        raise NotImplementedError("Phase 6")

    def peek(self):
        """Return the top value without removing it."""
        raise NotImplementedError("Phase 6")

    def is_empty(self):
        """Return True when nothing is stored."""
        raise NotImplementedError("Phase 6")

    def __len__(self):
        """Return the number of values."""
        raise NotImplementedError("Phase 6")
