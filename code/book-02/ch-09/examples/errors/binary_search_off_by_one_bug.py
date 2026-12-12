"""Intentional Debugging Lab bugs: binary search off-by-one & infinite loop."""

from __future__ import annotations


def buggy_misses_last_element(items: list[int], target: int) -> int | None:
    """BUG 1: `low < high` exits early when low == high, missing the target!"""
    low = 0
    high = len(items) - 1
    # BUG: Must be `while low <= high:` for closed interval [low, high]!
    while low < high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return None


def buggy_infinite_loop_search(items: list[int], target: int) -> int | None:
    """BUG 2: `high = mid` inside `low <= high` loops forever on miss!"""
    low = 0
    high = len(items) - 1
    steps = 0
    while low <= high:
        steps += 1
        if steps > len(items) + 5:
            raise RuntimeError(
                "Infinite loop detected: low=0, high=0, mid=0 never shrinks!"
            )
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            # BUG: Must be `high = mid - 1` so the interval strictly shrinks!
            high = mid
    return None


if __name__ == "__main__":
    data = [10, 20, 30, 40, 50]
    print("Misses 50? ->", buggy_misses_last_element(data, 50))
    buggy_infinite_loop_search(data, 5)
