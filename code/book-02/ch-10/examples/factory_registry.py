"""Simple Factory registry using Python first-class callables."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class Formatter(Protocol):
    def format_row(self, label: str, value: str) -> str: ...


class PlainFormatter:
    def format_row(self, label: str, value: str) -> str:
        return f"{label}: {value}"


class BulletFormatter:
    def format_row(self, label: str, value: str) -> str:
        return f"- **{label}**: {value}"


class PipeFormatter:
    def format_row(self, label: str, value: str) -> str:
        return f"| {label} | {value} |"


FormatterFactory = Callable[[], Formatter]

REGISTRY: dict[str, FormatterFactory] = {
    "plain": PlainFormatter,
    "bullet": BulletFormatter,
    "pipe": PipeFormatter,
}


def create_formatter(kind: str) -> Formatter:
    key = kind.strip().lower()
    factory = REGISTRY.get(key)
    if factory is None:
        supported = ", ".join(sorted(REGISTRY))
        raise ValueError(f"Unknown format '{kind}'. Choose: {supported}")
    return factory()


def main() -> None:
    for name in ("plain", "bullet", "pipe"):
        fmt = create_formatter(name)
        print(fmt.format_row("Occupancy", "84%"))


if __name__ == "__main__":
    main()
