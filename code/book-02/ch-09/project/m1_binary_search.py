"""Milestone 1: Generic iterative binary_search and lower_bound with steps."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol


class SupportsOrder(Protocol):
    """Any type supporting `<` and `==` for sorted binary search."""

    def __lt__(self, other: Any, /) -> bool: ...


@dataclass(frozen=True, slots=True)
class SearchOutcome:
    """Deterministic binary-search result and O(log n) step telemetry."""

    found: bool
    index: int | None
    steps: int


def is_sorted[K: SupportsOrder](keys: Sequence[K]) -> bool:
    """Verify non-decreasing sorted precondition in O(n)."""
    return all(not (keys[i + 1] < keys[i]) for i in range(len(keys) - 1))


def binary_search[K: SupportsOrder](
    sorted_keys: Sequence[K], target: K
) -> SearchOutcome:
    """Exact iterative binary search on closed interval [low, high]."""
    low = 0
    high = len(sorted_keys) - 1
    steps = 0

    while low <= high:
        steps += 1
        mid = (low + high) // 2
        candidate = sorted_keys[mid]
        if candidate == target:
            return SearchOutcome(found=True, index=mid, steps=steps)
        if candidate < target:
            low = mid + 1
        else:
            high = mid - 1

    return SearchOutcome(found=False, index=None, steps=steps)


def lower_bound[K: SupportsOrder](
    sorted_keys: Sequence[K], target: K
) -> SearchOutcome:
    """First index i with sorted_keys[i] >= target (matches bisect_left)."""
    low = 0
    high = len(sorted_keys)
    steps = 0

    while low < high:
        steps += 1
        mid = (low + high) // 2
        if sorted_keys[mid] < target:
            low = mid + 1
        else:
            high = mid

    found = low < len(sorted_keys)
    return SearchOutcome(
        found=found, index=low if found else None, steps=steps
    )


if __name__ == "__main__":
    catalog = [101, 204, 309, 412, 518, 620, 735, 840, 955]
    print("Sorted?", is_sorted(catalog))
    print("Exact 735:", binary_search(catalog, 735))
    print("Exact 500:", binary_search(catalog, 500))
    print("Lower >= 500:", lower_bound(catalog, 500))
