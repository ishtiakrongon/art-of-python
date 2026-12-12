"""Milestone 2: CatalogReportPipeline(ABC) Template Method with hooks."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol, final


class SupportsOrder(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


class UnsortedCatalogError(ValueError):
    """Raised when a pipeline attempts binary search on unsorted keys."""


@dataclass(frozen=True, slots=True)
class SearchOutcome:
    found: bool
    index: int | None
    steps: int


@dataclass(frozen=True, slots=True)
class PipelineReport[T]:
    """Structured output returned by every CatalogReportPipeline run."""

    pipeline_name: str
    record_count: int
    outcome: SearchOutcome
    matched_record: T | None
    summary: str


def is_sorted[K: SupportsOrder](keys: Sequence[K]) -> bool:
    return all(not (keys[i + 1] < keys[i]) for i in range(len(keys) - 1))


class CatalogReportPipeline[T, K: SupportsOrder](ABC):
    """Template Method base locking the invariant 5-step search workflow."""

    @final
    def run(self, target: K) -> PipelineReport[T]:
        """Invariant algorithm skeleton (Hollywood Principle!)."""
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
        """Optional hook: return a telemetry note or None by default."""
        return None

    @abstractmethod
    def execute_search(
        self, sorted_keys: Sequence[K], target: K
    ) -> SearchOutcome: ...

    @abstractmethod
    def format_summary(
        self, target: K, outcome: SearchOutcome, matched: T | None
    ) -> str: ...


if __name__ == "__main__":
    print(
        "CatalogReportPipeline defines abstract steps:",
        sorted(CatalogReportPipeline.__abstractmethods__),
    )
