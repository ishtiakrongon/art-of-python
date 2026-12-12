"""Milestone 3: Concrete BookIsbnSearchPipeline & PriceThresholdPipeline."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol, final, override


class SupportsOrder(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


class UnsortedCatalogError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class BookRecord:
    isbn: str
    title: str
    shelf: str
    price_yen: int


@dataclass(frozen=True, slots=True)
class SearchOutcome:
    found: bool
    index: int | None
    steps: int


@dataclass(frozen=True, slots=True)
class PipelineReport[T]:
    pipeline_name: str
    record_count: int
    outcome: SearchOutcome
    matched_record: T | None
    summary: str


def is_sorted[K: SupportsOrder](keys: Sequence[K]) -> bool:
    return all(not (keys[i + 1] < keys[i]) for i in range(len(keys) - 1))


def binary_search[K: SupportsOrder](
    sorted_keys: Sequence[K], target: K
) -> SearchOutcome:
    low, high = 0, len(sorted_keys) - 1
    steps = 0
    while low <= high:
        steps += 1
        mid = (low + high) // 2
        if sorted_keys[mid] == target:
            return SearchOutcome(True, mid, steps)
        if sorted_keys[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return SearchOutcome(False, None, steps)


def lower_bound[K: SupportsOrder](
    sorted_keys: Sequence[K], target: K
) -> SearchOutcome:
    low, high = 0, len(sorted_keys)
    steps = 0
    while low < high:
        steps += 1
        mid = (low + high) // 2
        if sorted_keys[mid] < target:
            low = mid + 1
        else:
            high = mid
    found = low < len(sorted_keys)
    return SearchOutcome(found, low if found else None, steps)


class CatalogReportPipeline[T, K: SupportsOrder](ABC):
    @final
    def run(self, target: K) -> PipelineReport[T]:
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
            self.name, len(records), outcome, matched, summary
        )

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def load_records(self) -> Sequence[T]: ...

    @abstractmethod
    def extract_key(self, record: T) -> K: ...

    def before_search(self, records: Sequence[T], target: K) -> str | None:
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
    """Concrete pipeline #1: exact ISBN lookup with telemetry hook."""

    def __init__(self, books: Sequence[BookRecord]) -> None:
        self._books = tuple(books)
        self.hook_log: list[str] = []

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
        note = f"[HOOK] Searching {len(records)} books for ISBN {target}"
        self.hook_log.append(note)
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
            return f"ISBN {target}: NOT FOUND ({outcome.steps} comparisons)"
        return (
            f"ISBN {target}: {matched.title} | Shelf {matched.shelf} "
            f"| ¥{matched.price_yen:,} ({outcome.steps} steps)"
        )


class PriceThresholdPipeline(CatalogReportPipeline[BookRecord, int]):
    """Concrete pipeline #2: first book at or above yen threshold."""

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
                f"Price >= ¥{target:,}: none in catalog "
                f"({outcome.steps} steps)"
            )
        return (
            f"Price >= ¥{target:,}: first match is {matched.title} "
            f"(¥{matched.price_yen:,}, idx={outcome.index}, "
            f"{outcome.steps} steps)"
        )


if __name__ == "__main__":
    sample = [
        BookRecord("978-01", "Python Foundations", "A-1", 2_400),
        BookRecord("978-02", "Algorithms in Practice", "B-2", 3_200),
        BookRecord("978-03", "Distributed Systems", "C-4", 4_800),
    ]
    isbn_pipe = BookIsbnSearchPipeline(sample)
    print(isbn_pipe.run("978-02").summary)
    print(isbn_pipe.hook_log[-1])

    price_pipe = PriceThresholdPipeline(sample)
    print(price_pipe.run(3_000).summary)
