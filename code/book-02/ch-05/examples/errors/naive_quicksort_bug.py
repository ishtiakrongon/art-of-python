"""Intentional Debugging Lab bug: naive first-element Quick Sort pivot."""

from __future__ import annotations


def naive_quick_sort(items: list[int]) -> list[int]:
    """BUG: Always picking items[0] degrades to O(n^2) on sorted input."""
    if len(items) <= 1:
        return list(items)
    pivot = items[0]
    rest = items[1:]
    less = [x for x in rest if x <= pivot]
    greater = [x for x in rest if x > pivot]
    return naive_quick_sort(less) + [pivot] + naive_quick_sort(greater)


def trigger_recursion_blowup() -> list[int]:
    """Sorted list of 1,200 ints exhausts Python's default recursion stack."""
    already_sorted = list(range(1200))
    return naive_quick_sort(already_sorted)


if __name__ == "__main__":
    trigger_recursion_blowup()
