"""Milestone 3: Fluent ReportBuilder producing validated frozen ReportSpec."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True, slots=True)
class ReportSection:
    heading: str
    body: str


@dataclass(frozen=True, slots=True)
class ReportSpec:
    title: str
    author: str
    sections: tuple[ReportSection, ...]
    tags: tuple[str, ...] = ()


class ReportBuilder:
    def __init__(self) -> None:
        self._title: str = ""
        self._author: str = ""
        self._sections: list[ReportSection] = []
        self._tags: list[str] = []

    def title(self, value: str) -> Self:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Report title must not be blank.")
        self._title = cleaned
        return self

    def author(self, value: str) -> Self:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Report author must not be blank.")
        self._author = cleaned
        return self

    def add_section(self, heading: str, body: str) -> Self:
        clean_heading = heading.strip()
        clean_body = body.strip()
        if not clean_heading or not clean_body:
            raise ValueError("Section heading and body must not be blank.")
        self._sections.append(ReportSection(clean_heading, clean_body))
        return self

    def with_tag(self, tag: str) -> Self:
        cleaned = tag.strip().lower()
        if not cleaned:
            raise ValueError("Tag must not be blank.")
        if cleaned not in self._tags:
            self._tags.append(cleaned)
        return self

    def build(self) -> ReportSpec:
        if not self._title:
            raise ValueError("Cannot build report without a title.")
        if not self._author:
            raise ValueError("Cannot build report without an author.")
        if not self._sections:
            raise ValueError("Report must contain at least one section.")
        return ReportSpec(
            title=self._title,
            author=self._author,
            sections=tuple(self._sections),
            tags=tuple(self._tags),
        )


def main() -> None:
    spec = (
        ReportBuilder()
        .title("Weekly Housekeeping Review")
        .author("Kenji Mori")
        .add_section("Turnaround", "Average room turnover: 24 minutes.")
        .add_section("Supplies", "Linen inventory healthy at 96%.")
        .with_tag("operations")
        .with_tag("weekly")
        .build()
    )
    print(spec)


if __name__ == "__main__":
    main()
