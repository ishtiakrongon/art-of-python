"""Milestone 1: SortStrategy Protocol and instrumented Insertion Sort."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol


class SupportsLt(Protocol):
    """Any value that supports the `<` comparison operator."""

    def __lt__(self, other: Any, /) -> bool: ...


@dataclass(frozen=True, slots=True)
class SortResult[T: SupportsLt]:
    """Deterministic output and comparison telemetry for one sort run."""

    algorithm: str
    items: tuple[T, ...]
    comparisons: int
    swaps_or_writes: int


class SortStrategy[T: SupportsLt](Protocol):
    """Structural contract for pluggable sorting algorithms."""

    @property
    def name(self) -> str: ...

    def sort(self, items: Sequence[T]) -> SortResult[T]: ...


class InsertionSortStrategy[T: SupportsLt]:
    """In-place shift sort: O(n^2) worst-case, O(n) on nearly-sorted data."""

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

        return SortResult(
            algorithm=self.name,
            items=tuple(data),
            comparisons=comparisons,
            swaps_or_writes=writes,
        )


if __name__ == "__main__":
    strategy = InsertionSortStrategy[int]()
    result = strategy.sort([9, 3, 7, 1, 5])
    print(f"{result.algorithm}: {list(result.items)}")
    print(
        f"Comparisons: {result.comparisons} "
        f"| Writes: {result.swaps_or_writes}"
    )
