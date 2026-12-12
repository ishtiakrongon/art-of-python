"""Abstract Factory aligning compatible document-rendering families."""

from __future__ import annotations

from typing import Protocol


class HeadingRenderer(Protocol):
    def render_heading(self, text: str) -> str: ...


class TableRenderer(Protocol):
    def render_rows(self, rows: list[tuple[str, str]]) -> str: ...


class DocumentThemeFactory(Protocol):
    def create_heading(self) -> HeadingRenderer: ...
    def create_table(self) -> TableRenderer: ...


class HtmlHeading:
    def render_heading(self, text: str) -> str:
        return f"<h1>{text}</h1>"


class HtmlTable:
    def render_rows(self, rows: list[tuple[str, str]]) -> str:
        body = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in rows)
        return f"<table>{body}</table>"


class HtmlThemeFactory:
    def create_heading(self) -> HeadingRenderer:
        return HtmlHeading()

    def create_table(self) -> TableRenderer:
        return HtmlTable()


class MarkdownHeading:
    def render_heading(self, text: str) -> str:
        return f"# {text}"


class MarkdownTable:
    def render_rows(self, rows: list[tuple[str, str]]) -> str:
        lines = ["| Metric | Value |", "|---|---|"]
        lines.extend(f"| {k} | {v} |" for k, v in rows)
        return "\n".join(lines)


class MarkdownThemeFactory:
    def create_heading(self) -> HeadingRenderer:
        return MarkdownHeading()

    def create_table(self) -> TableRenderer:
        return MarkdownTable()


def render_summary(
    title: str,
    rows: list[tuple[str, str]],
    factory: DocumentThemeFactory,
) -> str:
    heading = factory.create_heading()
    table = factory.create_table()
    return f"{heading.render_heading(title)}\n{table.render_rows(rows)}"


def main() -> None:
    metrics = [("Rooms Ready", "42"), ("VIP Arrivals", "6")]
    print(render_summary("Shift Brief", metrics, MarkdownThemeFactory()))
    print("---")
    print(render_summary("Shift Brief", metrics, HtmlThemeFactory()))


if __name__ == "__main__":
    main()
