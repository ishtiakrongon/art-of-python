"""Configurable Report & Document Builder (Chapter 10 Complete Reference)."""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol, Self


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


class ReportService:
    """Renders ReportSpec documents using an injected ExporterRegistry."""

    def __init__(self, registry: ExporterRegistry) -> None:
        self._registry = registry

    def render(self, spec: ReportSpec, format_name: str) -> str:
        exporter = self._registry.create(format_name)
        return exporter.export(spec)


def build_default_registry() -> ExporterRegistry:
    registry = ExporterRegistry()
    registry.register("markdown", MarkdownExporter)
    registry.register("json", JsonExporter)
    registry.register("csv", CsvExporter)
    return registry


def main() -> None:
    registry = build_default_registry()
    service = ReportService(registry)

    spec = (
        ReportBuilder()
        .title("Night Audit Summary")
        .author("Hana Sato")
        .add_section("Occupancy", "44 of 50 rooms occupied (88%).")
        .add_section("Revenue", "Room revenue reached ¥640,000.")
        .with_tag("finance")
        .with_tag("daily")
        .build()
    )

    for fmt in ("markdown", "csv", "json"):
        print(f"=== {fmt.upper()} ===")
        print(service.render(spec, fmt))
        print()


if __name__ == "__main__":
    main()
