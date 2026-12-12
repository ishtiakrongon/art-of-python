"""Complete Reference: Catalog Binary-Search Pipeline (Chapter 9)."""

from __future__ import annotations

import bisect
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol, final, override


class SupportsOrder(Protocol):
    """Structural contract for values comparable with `<`."""

    def __lt__(self, other: Any, /) -> bool: ...


class UnsortedCatalogError(ValueError):
    """Raised when binary search precondition (sorted keys) is violated."""


@dataclass(frozen=True, slots=True)
class BookRecord:
    """Immutable library & campus bookstore catalog record."""

    isbn: str
    title: str
    shelf: str
    price_yen: int


@dataclass(frozen=True, slots=True)
class SearchOutcome:
    """Deterministic binary-search result and O(log n) step count."""

    found: bool
    index: int | None
    steps: int


@dataclass(frozen=True, slots=True)
class PipelineReport[T]:
    """Structured output produced by CatalogReportPipeline.run()."""

    pipeline_name: str
    record_count: int
    outcome: SearchOutcome
    matched_record: T | None
    summary: str


def is_sorted[K: SupportsOrder](keys: Sequence[K]) -> bool:
    """Verify non-decreasing key order in O(n)."""
    return all(not (keys[i + 1] < keys[i]) for i in range(len(keys) - 1))


def binary_search[K: SupportsOrder](
    sorted_keys: Sequence[K], target: K
) -> SearchOutcome:
    """Iterative exact binary search on closed interval [low, high]."""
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
    """Iterative lower-bound search on half-open [low, high) (bisect_left)."""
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


class CatalogReportPipeline[T, K: SupportsOrder](ABC):
    """Template Method base enforcing the invariant search workflow."""

    @final
    def run(self, target: K) -> PipelineReport[T]:
        """Fixed skeleton: load -> verify sorted -> hook -> search -> fmt."""
        records = self.load_records()
        keys = [self.extract_key(rec) for rec in records]
        if not is_sorted(keys):
            raise UnsortedCatalogError(
                f"{self.name}: catalog keys must be sorted before search."
            )
        self.before_search(records, target)
        outcome = self.execute_search(keys, target)
        matched = (
            records[outcome.index]
            if outcome.found and outcome.index is not None
            else None
        )
        summary = self.format_summary(target, outcome, matched)
        return PipelineReport(
            pipeline_name=self.name,
            record_count=len(records),
            outcome=outcome,
            matched_record=matched,
            summary=summary,
        )

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def load_records(self) -> Sequence[T]: ...

    @abstractmethod
    def extract_key(self, record: T) -> K: ...

    def before_search(self, records: Sequence[T], target: K) -> str | None:
        """Optional hook: default returns None; subclasses may override."""
        return None

    @abstractmethod
    def execute_search(
        self, sorted_keys: Sequence[K], target: K
    ) -> SearchOutcome: ...

    @abstractmethod
    def format_summary(
        self, target: K, outcome: SearchOutcome, matched: T | None
    ) -> str: ...


class BookIsbnSearchPipeline(CatalogReportPipeline[BookRecord, str]):
    """Exact ISBN binary-search pipeline overriding the before_search hook."""

    def __init__(self, books: Sequence[BookRecord]) -> None:
        self._books = tuple(books)
        self.hook_events: list[str] = []

    @property
    @override
    def name(self) -> str:
        return "BookIsbnSearch"

    @override
    def load_records(self) -> Sequence[BookRecord]:
        return self._books

    @override
    def extract_key(self, record: BookRecord) -> str:
        return record.isbn

    @override
    def before_search(
        self, records: Sequence[BookRecord], target: str
    ) -> str | None:
        note = f"Scanning {len(records)} ISBN-sorted books for {target}"
        self.hook_events.append(note)
        return note

    @override
    def execute_search(
        self, sorted_keys: Sequence[str], target: str
    ) -> SearchOutcome:
        return binary_search(sorted_keys, target)

    @override
    def format_summary(
        self,
        target: str,
        outcome: SearchOutcome,
        matched: BookRecord | None,
    ) -> str:
        if matched is None:
            return f"ISBN {target}: NOT FOUND ({outcome.steps} steps)"
        return (
            f"ISBN {target}: {matched.title} | Shelf {matched.shelf} "
            f"| ¥{matched.price_yen:,} ({outcome.steps} steps)"
        )


class PriceThresholdPipeline(CatalogReportPipeline[BookRecord, int]):
    """Lower-bound price threshold pipeline (uses default no-op hook)."""

    def __init__(self, books: Sequence[BookRecord]) -> None:
        self._books = tuple(books)

    @property
    @override
    def name(self) -> str:
        return "PriceThresholdSearch"

    @override
    def load_records(self) -> Sequence[BookRecord]:
        return self._books

    @override
    def extract_key(self, record: BookRecord) -> int:
        return record.price_yen

    @override
    def execute_search(
        self, sorted_keys: Sequence[int], target: int
    ) -> SearchOutcome:
        return lower_bound(sorted_keys, target)

    @override
    def format_summary(
        self,
        target: int,
        outcome: SearchOutcome,
        matched: BookRecord | None,
    ) -> str:
        if matched is None:
            return (
                f"Price >= ¥{target:,}: no catalog item "
                f"({outcome.steps} steps)"
            )
        return (
            f"Price >= ¥{target:,}: {matched.title} "
            f"(¥{matched.price_yen:,}, idx={outcome.index}, "
            f"{outcome.steps} steps)"
        )


def verify_bisect_parity(sorted_prices: Sequence[int], target: int) -> bool:
    """Confirm our lower_bound index matches stdlib bisect.bisect_left."""
    outcome = lower_bound(sorted_prices, target)
    stdlib_idx = bisect.bisect_left(sorted_prices, target)
    expected_idx = stdlib_idx if stdlib_idx < len(sorted_prices) else None
    return outcome.index == expected_idx


def build_campus_catalog() -> list[BookRecord]:
    """Deterministic 9-book catalog sorted by ISBN (and ascending price)."""
    return [
        BookRecord("978-010", "Discrete Math Basics", "A-01", 1_800),
        BookRecord("978-022", "Python Fundamentals", "A-04", 2_200),
        BookRecord("978-035", "Clean Object Design", "B-02", 2_600),
        BookRecord("978-041", "Data Structures Core", "B-05", 2_900),
        BookRecord("978-058", "Relational Databases", "C-01", 3_400),
        BookRecord("978-064", "Computer Networks", "C-03", 3_800),
        BookRecord("978-079", "Operating Systems", "D-02", 4_200),
        BookRecord("978-083", "Distributed Systems", "D-06", 4_600),
        BookRecord("978-095", "Compiler Construction", "E-01", 5_100),
    ]


def main() -> None:
    catalog = build_campus_catalog()

    isbn_pipeline = BookIsbnSearchPipeline(catalog)
    r_hit = isbn_pipeline.run("978-079")
    r_miss = isbn_pipeline.run("978-050")
    print(r_hit.summary)
    print(r_miss.summary)
    print("Hook telemetry:", isbn_pipeline.hook_events)

    price_pipeline = PriceThresholdPipeline(catalog)
    r_price = price_pipeline.run(3_500)
    print(r_price.summary)
    prices = [b.price_yen for b in catalog]
    print("Matches stdlib bisect_left?", verify_bisect_parity(prices, 3_500))


if __name__ == "__main__":
    main()
