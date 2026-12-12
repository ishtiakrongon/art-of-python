"""Complete Reference: Multi-Algorithm Sorting Benchmark Engine (Ch 5)."""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol


class SupportsLt(Protocol):
    """Structural contract for values comparable with `<`."""

    def __lt__(self, other: Any, /) -> bool: ...


@dataclass(frozen=True, slots=True)
class SortResult[T: SupportsLt]:
    """Immutable result and deterministic work telemetry for one sort."""

    algorithm: str
    items: tuple[T, ...]
    comparisons: int
    swaps_or_writes: int


class SortStrategy[T: SupportsLt](Protocol):
    """Strategy Protocol implemented structurally by all sorting engines."""

    @property
    def name(self) -> str: ...

    def sort(self, items: Sequence[T]) -> SortResult[T]: ...


class InsertionSortStrategy[T: SupportsLt]:
    """Stable in-place shift sort: O(n^2) worst, O(n) on nearly sorted."""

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
    """Stable divide-and-conquer sort: guaranteed O(n log n) comparisons."""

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


class QuickSortStrategy[T: SupportsLt]:
    """Median-of-three 3-way Quick Sort resilient to sorted/duplicate data."""

    @property
    def name(self) -> str:
        return "QuickSort"

    def sort(self, items: Sequence[T]) -> SortResult[T]:
        comparisons = 0
        writes = 0

        def median_of_three(seq: list[T]) -> T:
            nonlocal comparisons
            c = [seq[0], seq[len(seq) // 2], seq[-1]]
            comparisons += 1
            if c[1] < c[0]:
                c[0], c[1] = c[1], c[0]
            comparisons += 1
            if c[2] < c[1]:
                c[1], c[2] = c[2], c[1]
                comparisons += 1
                if c[1] < c[0]:
                    c[0], c[1] = c[1], c[0]
            return c[1]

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

        return SortResult(
            self.name, tuple(quick_sort(list(items))), comparisons, writes
        )


class TimsortStrategy[T: SupportsLt]:
    """Python's built-in adaptive hybrid sort instrumented for comparisons."""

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
    """Context holding one active SortStrategy (HAS-A composition)."""

    def __init__(self, strategy: SortStrategy[T]) -> None:
        self._strategy = strategy

    @property
    def strategy_name(self) -> str:
        return self._strategy.name

    def set_strategy(self, strategy: SortStrategy[T]) -> None:
        self._strategy = strategy

    def run(self, items: Sequence[T]) -> SortResult[T]:
        return self._strategy.sort(items)


@dataclass(frozen=True, slots=True)
class BenchmarkRow:
    dataset: str
    algorithm: str
    size: int
    comparisons: int
    swaps_or_writes: int
    verified: bool


class BenchmarkRunner:
    """Runs multiple SortStrategy plugins over named integer fixtures."""

    def __init__(self, strategies: Sequence[SortStrategy[int]]) -> None:
        if not strategies:
            raise ValueError("Provide at least one SortStrategy.")
        self._strategies = tuple(strategies)

    def run_suite(
        self, datasets: Mapping[str, Sequence[int]]
    ) -> list[BenchmarkRow]:
        rows: list[BenchmarkRow] = []
        engine = SortingEngine[int](self._strategies[0])
        for dataset_name, values in datasets.items():
            expected = tuple(sorted(values))
            for strategy in self._strategies:
                engine.set_strategy(strategy)
                result = engine.run(values)
                rows.append(
                    BenchmarkRow(
                        dataset=dataset_name,
                        algorithm=result.algorithm,
                        size=len(values),
                        comparisons=result.comparisons,
                        swaps_or_writes=result.swaps_or_writes,
                        verified=(result.items == expected),
                    )
                )
        return rows

    def render_report(self, rows: Sequence[BenchmarkRow]) -> str:
        header = (
            f"{'Dataset':<14} | {'Algorithm':<14} | {'N':>4} "
            f"| {'Comparisons':>11} | {'Writes':>7} | {'OK':<4}"
        )
        divider = "-" * len(header)
        lines = [header, divider]
        for row in rows:
            status = "PASS" if row.verified else "FAIL"
            lines.append(
                f"{row.dataset:<14} | {row.algorithm:<14} | {row.size:>4} "
                f"| {row.comparisons:>11,} | {row.swaps_or_writes:>7,} "
                f"| {status:<4}"
            )
        return "\n".join(lines)


def build_default_fixtures(size: int = 120) -> dict[str, list[int]]:
    """Deterministic datasets exposing each algorithm's strengths."""
    rng = random.Random(42)
    nearly = list(range(size))
    for idx in range(0, size - 1, 20):
        nearly[idx], nearly[idx + 1] = nearly[idx + 1], nearly[idx]
    return {
        "nearly_sorted": nearly,
        "reversed": list(range(size, 0, -1)),
        "random_seed42": [rng.randint(1, 500) for _ in range(size)],
        "few_unique": [rng.choice([10, 20, 30, 40]) for _ in range(size)],
    }


def main() -> None:
    strategies: list[SortStrategy[int]] = [
        InsertionSortStrategy(),
        MergeSortStrategy(),
        QuickSortStrategy(),
        TimsortStrategy(),
    ]
    runner = BenchmarkRunner(strategies)
    fixtures = build_default_fixtures(size=120)
    rows = runner.run_suite(fixtures)
    print(runner.render_report(rows))


if __name__ == "__main__":
    main()
