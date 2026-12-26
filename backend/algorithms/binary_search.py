"""Binary search.

Textbook: exercise 2.3-6. The book looks for one value. We look for a border: how many items of a
sorted list are at or below a limit. So the search does not end at the first equal value.
"""
from typing import Any, Callable


def count_up_to(sorted_items: list, limit: float, key: Callable[[Any], float]) -> int:
    """Return how many items have key(item) <= limit. O(log k)."""
    first = 0
    last = len(sorted_items) - 1
    while first <= last:
        middle = (first + last) // 2
        if key(sorted_items[middle]) <= limit:
            first = middle + 1       # this item and all before it count; look right for more
        else:
            last = middle - 1        # this item and all after it are too large
    return first                     # everything before position first is within the limit
