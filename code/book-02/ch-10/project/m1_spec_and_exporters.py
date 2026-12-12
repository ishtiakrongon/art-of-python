"""Milestone 1: Frozen report models and the Exporter Protocol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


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


class Exporter(Protocol):
    def export(self, spec: ReportSpec) -> str: ...


class MarkdownExporter:
    def export(self, spec: ReportSpec) -> str:
        lines = [f"# {spec.title}", f"_Author: {spec.author}_"]
        if spec.tags:
            lines.append(f"Tags: {', '.join(spec.tags)}")
        for section in spec.sections:
            lines.append("")
            lines.append(f"## {section.heading}")
            lines.append(section.body)
        return "\n".join(lines)


def main() -> None:
    spec = ReportSpec(
        title="Night Audit Summary",
        author="Hana Sato",
        sections=(
            ReportSection("Occupancy", "44 of 50 rooms occupied (88%)."),
            ReportSection("Revenue", "Room revenue reached ¥640,000."),
        ),
        tags=("finance", "daily"),
    )
    print(MarkdownExporter().export(spec))


if __name__ == "__main__":
    main()
