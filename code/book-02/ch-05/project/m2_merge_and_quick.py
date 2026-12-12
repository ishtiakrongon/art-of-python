"""Milestone 2: Add Merge Sort and median-of-three Quick Sort strategies."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol


class SupportsLt(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


@dataclass(frozen=True, slots=True)
class SortResult[T: SupportsLt]:
    algorithm: str
    items: tuple[T, ...]
    comparisons: int
    swaps_or_writes: int


class SortStrategy[T: SupportsLt](Protocol):
    @property
    def name(self) -> str: ...

    def sort(self, items: Sequence[T]) -> SortResult[T]: ...


class InsertionSortStrategy[T: SupportsLt]:
    @property
    def name(self) -> str:
        return "InsertionSort"

    def sort(self, items: Sequence[T]) -> SortResult[T]:
        data = list(items)
        comparisons = 0
        writes = 0
        for i in range(1, len(data)):
            current = data[i]
            j = i - 1
            while j >= 0:
                comparisons += 1
                if current < data[j]:
                    data[j + 1] = data[j]
                    writes += 1
                    j -= 1
                else:
                    break
            data[j + 1] = current
            writes += 1
        return SortResult(self.name, tuple(data), comparisons, writes)


class MergeSortStrategy[T: SupportsLt]:
    """Stable O(n log n) divide-and-conquer sort with O(n) extra space."""

    @property
    def name(self) -> str:
        return "MergeSort"

    def sort(self, items: Sequence[T]) -> SortResult[T]:
        comparisons = 0
        writes = 0

        def merge_sort(seq: list[T]) -> list[T]:
            nonlocal comparisons, writes
            if len(seq) <= 1:
                return seq
            mid = len(seq) // 2
            left = merge_sort(seq[:mid])
            right = merge_sort(seq[mid:])

            merged: list[T] = []
            i = j = 0
            while i < len(left) and j < len(right):
                comparisons += 1
                # Stable tie-breaking: left wins unless right < left.
                if right[j] < left[i]:
                    merged.append(right[j])
                    j += 1
                else:
                    merged.append(left[i])
                    i += 1
                writes += 1
            while i < len(left):
                merged.append(left[i])
                i += 1
                writes += 1
            while j < len(right):
                merged.append(right[j])
                j += 1
                writes += 1
            return merged

        sorted_data = merge_sort(list(items))
        return SortResult(self.name, tuple(sorted_data), comparisons, writes)


class QuickSortStrategy[T: SupportsLt]:
    """Median-of-three 3-way Quick Sort: avoids O(n^2) on sorted input."""

    @property
    def name(self) -> str:
        return "QuickSort"

    def sort(self, items: Sequence[T]) -> SortResult[T]:
        comparisons = 0
        writes = 0

        def median_of_three(seq: list[T]) -> T:
            nonlocal comparisons
            first = seq[0]
            middle = seq[len(seq) // 2]
            last = seq[-1]
            candidates = [first, middle, last]
            # Sort 3 candidates with at most 3 comparisons.
            comparisons += 1
            if candidates[1] < candidates[0]:
                candidates[0], candidates[1] = candidates[1], candidates[0]
            comparisons += 1
            if candidates[2] < candidates[1]:
                candidates[1], candidates[2] = candidates[2], candidates[1]
                comparisons += 1
                if candidates[1] < candidates[0]:
                    candidates[0], candidates[1] = (
                        candidates[1],
                        candidates[0],
                    )
            return candidates[1]

        def quick_sort(seq: list[T]) -> list[T]:
            nonlocal comparisons, writes
            if len(seq) <= 1:
                return seq
            pivot = median_of_three(seq)
            less: list[T] = []
            equal: list[T] = []
            greater: list[T] = []
            for item in seq:
                comparisons += 1
                if item < pivot:
                    less.append(item)
                else:
                    comparisons += 1
                    if pivot < item:
                        greater.append(item)
                    else:
                        equal.append(item)
                writes += 1
            return quick_sort(less) + equal + quick_sort(greater)

        sorted_data = quick_sort(list(items))
        return SortResult(self.name, tuple(sorted_data), comparisons, writes)


if __name__ == "__main__":
    sample = [42, 17, 8, 99, 23, 8, 54, 31]
    strategies: list[SortStrategy[int]] = [
        InsertionSortStrategy(),
        MergeSortStrategy(),
        QuickSortStrategy(),
    ]
    for strat in strategies:
        res = strat.sort(sample)
        print(
            f"{res.algorithm:<14} | cmp={res.comparisons:>3} "
            f"| out={list(res.items)}"
        )
