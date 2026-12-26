"""Merge sort.

Textbook: section 2.3 (MERGE, MERGE-SORT). Here the items are compared by key(item).
"""
from typing import Any, Callable

KeyFunction = Callable[[Any], Any]


def merge_sort(items: list, key: KeyFunction) -> list:
    """Return a new list ordered by key(item). Stable, always O(k log k). O(k) extra space."""
    result = []
    for item in items:               # work on a copy, so the caller's list does not change
        result.append(item)
    sort_part(result, key, 0, len(result) - 1)
    return result


def sort_part(items: list, key: KeyFunction, first: int, last: int) -> None:
    """Sort items[first] to items[last]: divide in the middle, sort both halves, merge them."""
    if first >= last:                # zero or one item is already sorted
        return
    middle = (first + last) // 2
    sort_part(items, key, first, middle)
    sort_part(items, key, middle + 1, last)
    merge(items, key, first, middle, last)


def merge(items: list, key: KeyFunction, first: int, middle: int, last: int) -> None:
    """Join the sorted halves items[first..middle] and items[middle+1..last]. O(last - first)."""
    left = items[first:middle + 1]
    right = items[middle + 1:last + 1]
    i = 0
    j = 0
    place = first
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):    # <= takes the left one when equal: this keeps it stable
            items[place] = left[i]
            i += 1
        else:
            items[place] = right[j]
            j += 1
        place += 1
    while i < len(left):                     # one half is used up; copy the rest of the other
        items[place] = left[i]
        i += 1
        place += 1
    while j < len(right):
        items[place] = right[j]
        j += 1
        place += 1
