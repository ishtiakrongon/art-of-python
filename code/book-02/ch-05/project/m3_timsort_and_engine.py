"""Milestone 3: Timsort adapter and runtime-swappable SortingEngine."""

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

        return SortResult(
            self.name, tuple(merge_sort(list(items))), comparisons, writes
        )


class TimsortStrategy[T: SupportsLt]:
    """Wraps Python's built-in sorted() (Timsort) with comparison counting."""

    @property
    def name(self) -> str:
        return "Timsort"

    def sort(self, items: Sequence[T]) -> SortResult[T]:
        comparisons = 0

        class _CountedBox:
            __slots__ = ("value",)

            def __init__(self, value: T) -> None:
                self.value = value

            def __lt__(self, other: _CountedBox) -> bool:
                nonlocal comparisons
                comparisons += 1
                return bool(self.value < other.value)

        sorted_items = sorted(items, key=_CountedBox)
        return SortResult(
            algorithm=self.name,
            items=tuple(sorted_items),
            comparisons=comparisons,
            swaps_or_writes=len(sorted_items),
        )


class SortingEngine[T: SupportsLt]:
    """Context object delegating sorting to a pluggable SortStrategy."""

    def __init__(self, strategy: SortStrategy[T]) -> None:
        self._strategy = strategy

    @property
    def strategy_name(self) -> str:
        return self._strategy.name

    def set_strategy(self, strategy: SortStrategy[T]) -> None:
        """Swap algorithms at runtime without changing caller code."""
        self._strategy = strategy

    def run(self, items: Sequence[T]) -> SortResult[T]:
        return self._strategy.sort(items)


if __name__ == "__main__":
    nearly_sorted = [1, 2, 3, 4, 5, 6, 7, 9, 8, 10]
    engine = SortingEngine[int](InsertionSortStrategy())
    r1 = engine.run(nearly_sorted)
    print(f"{engine.strategy_name:<14} -> cmp={r1.comparisons}")

    engine.set_strategy(TimsortStrategy())
    r2 = engine.run(nearly_sorted)
    print(f"{engine.strategy_name:<14} -> cmp={r2.comparisons}")
