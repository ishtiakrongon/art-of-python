"""Milestone 2: Multi-format exporters wired through a Factory Registry."""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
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


class JsonExporter:
    def export(self, spec: ReportSpec) -> str:
        payload = {
            "title": spec.title,
            "author": spec.author,
            "tags": list(spec.tags),
            "sections": [
                {"heading": s.heading, "body": s.body} for s in spec.sections
            ],
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)


class CsvExporter:
    def export(self, spec: ReportSpec) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(["title", "author", "heading", "body"])
        for section in spec.sections:
            writer.writerow(
                [spec.title, spec.author, section.heading, section.body]
            )
        return buf.getvalue().rstrip("\n")


ExporterFactory = Callable[[], Exporter]


class ExporterRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, ExporterFactory] = {}

    def register(self, format_name: str, factory: ExporterFactory) -> None:
        key = format_name.strip().lower()
        if not key:
            raise ValueError("format_name must not be blank.")
        if key in self._factories:
            raise ValueError(f"Exporter already registered: '{key}'")
        self._factories[key] = factory

    def create(self, format_name: str) -> Exporter:
        key = format_name.strip().lower()
        factory = self._factories.get(key)
        if factory is None:
            supported = ", ".join(sorted(self._factories))
            raise KeyError(
                f"Unknown format '{format_name}'. Registered: {supported}"
            )
        return factory()

    def available_formats(self) -> tuple[str, ...]:
        return tuple(sorted(self._factories))


def build_default_registry() -> ExporterRegistry:
    registry = ExporterRegistry()
    registry.register("markdown", MarkdownExporter)
    registry.register("json", JsonExporter)
    registry.register("csv", CsvExporter)
    return registry


def main() -> None:
    registry = build_default_registry()
    spec = ReportSpec(
        title="Night Audit",
        author="Hana Sato",
        sections=(ReportSection("Occupancy", "88%"),),
    )
    for fmt in registry.available_formats():
        print(f"=== {fmt.upper()} ===")
        print(registry.create(fmt).export(spec))


if __name__ == "__main__":
    main()
