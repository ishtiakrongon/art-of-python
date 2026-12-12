"""Comparing hand-rolled iterative binary search with stdlib bisect."""

from __future__ import annotations

import bisect
from collections.abc import Sequence


def lower_bound(sorted_items: Sequence[int], target: int) -> int:
    """Return first index i where sorted_items[i] >= target (O(log n))."""
    low = 0
    high = len(sorted_items)  # Half-open interval [low, high)
    while low < high:
        mid = (low + high) // 2
        if sorted_items[mid] < target:
            low = mid + 1
        else:
            high = mid
    return low


def exact_search_with_bisect(
    sorted_items: Sequence[int], target: int
) -> int | None:
    """Standard-library exact binary search using C-accelerated bisect."""
    idx = bisect.bisect_left(sorted_items, target)
    if idx < len(sorted_items) and sorted_items[idx] == target:
        return idx
    return None


if __name__ == "__main__":
    prices = [1200, 1800, 2400, 2400, 3100, 4500]
    for query in (1200, 2400, 2500, 5000):
        lb = lower_bound(prices, query)
        bl = bisect.bisect_left(prices, query)
        exact = exact_search_with_bisect(prices, query)
        print(
            f"target={query:>4} | lower_bound={lb} | bisect_left={bl} "
            f"| exact={exact}"
        )
