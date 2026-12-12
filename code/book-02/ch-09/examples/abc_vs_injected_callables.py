"""Pythonic comparison: ABC Template Method vs. injected step callables."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import final, override


# Approach A: ABC Template Method (great for cohesive multi-step recipes)
class ExportTemplate(ABC):
    @final
    def run(self, raw_values: list[int]) -> str:
        cleaned = sorted(raw_values)
        self.before_format(cleaned)
        return self.format_output(cleaned)

    def before_format(self, values: list[int]) -> bool:
        """Optional hook: return True to proceed (subclasses may override)."""
        return True

    @abstractmethod
    def format_output(self, values: list[int]) -> str: ...


class CsvExport(ExportTemplate):
    @override
    def format_output(self, values: list[int]) -> str:
        return ",".join(str(v) for v in values)


# Approach B: Functional composition (wins when only 1-2 steps vary!)
def run_composed_export(
    raw_values: list[int],
    formatter: Callable[[list[int]], str],
    before_format: Callable[[list[int]], None] | None = None,
) -> str:
    cleaned = sorted(raw_values)
    if before_format is not None:
        before_format(cleaned)
    return formatter(cleaned)


if __name__ == "__main__":
    nums = [30, 10, 20]
    print("ABC Template:", CsvExport().run(nums))
    print(
        "Composed fn: ",
        run_composed_export(nums, lambda xs: " | ".join(map(str, xs))),
    )
