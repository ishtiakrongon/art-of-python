"""Pytest verification suite for Book 2, Chapter 10."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

CH10_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH10_DIR / "project"
EXAMPLES_DIR = CH10_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rb = load_module(PROJECT_DIR / "report_builder.py", "b02_c10_report_builder")
m1 = load_module(PROJECT_DIR / "m1_spec_and_exporters.py", "b02_c10_m1")
m2 = load_module(PROJECT_DIR / "m2_factory_registry.py", "b02_c10_m2")
m3 = load_module(PROJECT_DIR / "m3_fluent_builder.py", "b02_c10_m3")
ex_reg = load_module(EXAMPLES_DIR / "factory_registry.py", "b02_c10_ex_reg")
ex_af = load_module(
    EXAMPLES_DIR / "abstract_factory_families.py", "b02_c10_ex_af"
)
ex_di = load_module(EXAMPLES_DIR / "singleton_vs_di.py", "b02_c10_ex_di")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "singleton_leak_bug.py", "b02_c10_ex_bug"
)


def test_builder_produces_immutable_spec_and_deduplicates_tags() -> None:
    builder = (
        rb.ReportBuilder()
        .title("  Night Audit  ")
        .author("Hana Sato")
        .add_section("Occupancy", "88%")
        .with_tag("Finance")
        .with_tag("finance")
        .with_tag("daily")
    )
    spec = builder.build()
    assert spec.title == "Night Audit"
    assert spec.tags == ("finance", "daily")
    assert len(spec.sections) == 1

    # Mutating builder after build() does not affect frozen spec
    builder.add_section("Extra", "Late note")
    assert len(spec.sections) == 1

    with pytest.raises(AttributeError):
        spec.title = "Mutated"  # type: ignore[misc]


def test_builder_rejects_incomplete_or_blank_inputs() -> None:
    with pytest.raises(ValueError, match="without a title"):
        rb.ReportBuilder().author("Hana").add_section("A", "B").build()

    with pytest.raises(ValueError, match="without an author"):
        rb.ReportBuilder().title("Audit").add_section("A", "B").build()

    with pytest.raises(ValueError, match="at least one section"):
        rb.ReportBuilder().title("Audit").author("Hana").build()

    with pytest.raises(ValueError, match="blank"):
        rb.ReportBuilder().title("   ")


def test_registry_exports_markdown_json_and_csv() -> None:
    registry = rb.build_default_registry()
    service = rb.ReportService(registry)
    spec = (
        rb.ReportBuilder()
        .title("Shift Report")
        .author("Kenji Mori")
        .add_section("Rooms", "42 ready")
        .with_tag("ops")
        .build()
    )

    md = service.render(spec, "markdown")
    assert "# Shift Report" in md
    assert "Tags: ops" in md
    assert "## Rooms" in md

    parsed = json.loads(service.render(spec, "JSON"))
    assert parsed["title"] == "Shift Report"
    assert parsed["sections"] == [{"heading": "Rooms", "body": "42 ready"}]

    csv_out = service.render(spec, "csv")
    assert csv_out.splitlines()[0] == "title,author,heading,body"
    assert "Shift Report,Kenji Mori,Rooms,42 ready" in csv_out


def test_registry_rejects_duplicate_and_unknown_formats() -> None:
    registry = rb.build_default_registry()
    with pytest.raises(ValueError, match="already registered"):
        registry.register("markdown", rb.MarkdownExporter)

    with pytest.raises(KeyError, match="Unknown format"):
        registry.create("pdf")


def test_injected_custom_registry_stays_isolated() -> None:
    class StubExporter:
        def export(self, spec) -> str:
            return f"STUB:{spec.title}"

    custom_reg = rb.ExporterRegistry()
    custom_reg.register("stub", StubExporter)
    service = rb.ReportService(custom_reg)
    spec = (
        rb.ReportBuilder()
        .title("Isolated")
        .author("Aoi")
        .add_section("S", "Body")
        .build()
    )
    assert service.render(spec, "stub") == "STUB:Isolated"
    assert rb.build_default_registry().available_formats() == (
        "csv",
        "json",
        "markdown",
    )


def test_examples_and_milestones() -> None:
    assert ex_reg.create_formatter("bullet").format_row("A", "1") == (
        "- **A**: 1"
    )
    with pytest.raises(ValueError, match="Unknown format"):
        ex_reg.create_formatter("xml")

    html_out = ex_af.render_summary(
        "Brief", [("K", "V")], ex_af.HtmlThemeFactory()
    )
    assert "<h1>Brief</h1>" in html_out
    assert "<tr><td>K</td><td>V</td></tr>" in html_out

    usd = ex_di.RevenueBanner(
        ex_di.ReportSettings(currency_symbol="$", include_footer=False)
    )
    assert usd.format_total(500) == "Total: $500"
    assert "¥100" in ex_di.RevenueBanner().format_total(100)

    assert "Night Audit" in m1.MarkdownExporter().export(
        m1.ReportSpec("Night Audit", "Hana", (m1.ReportSection("A", "B"),))
    )
    assert m2.build_default_registry().available_formats() == (
        "csv",
        "json",
        "markdown",
    )
    assert (
        m3.ReportBuilder()
        .title("T")
        .author("A")
        .add_section("H", "B")
        .build()
        .title
        == "T"
    )


def test_debugging_lab_singleton_state_leak_fails_isolation() -> None:
    # Reset singleton before triggering deterministic leak
    ex_bug.ReportConfigSingleton._instance = None
    with pytest.raises(AssertionError, match="Singleton state leaked"):
        ex_bug.trigger_bug()
