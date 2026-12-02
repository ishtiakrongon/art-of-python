"""Guided Project — Milestone 1: Cooperative Diamond Mixin Formatter."""

from typing import override


class BaseFormatter:
    def __init__(self) -> None:
        self.base_calls = 0

    def format_message(self, message: str) -> str:
        self.base_calls += 1
        return " ".join(message.split())


class PrefixMixin(BaseFormatter):
    prefix = "[HOTEL]"

    @override
    def format_message(self, message: str) -> str:
        return f"{self.prefix} {super().format_message(message)}"


class TimestampMixin(BaseFormatter):
    timestamp = "08:30"

    @override
    def format_message(self, message: str) -> str:
        return f"({self.timestamp}) {super().format_message(message)}"


class UrgentAlertFormatter(TimestampMixin, PrefixMixin):
    prefix = "[URGENT]"
    timestamp = "09:15"


def mro_names(cls: type) -> list[str]:
    return [c.__name__ for c in cls.__mro__]


def main() -> None:
    fmt = UrgentAlertFormatter()
    out = fmt.format_message("   Room   305   needs   linen   ")
    print("MRO:", " -> ".join(mro_names(UrgentAlertFormatter)))
    print("Base calls:", fmt.base_calls)
    print("Formatted:", out)


if __name__ == "__main__":
    main()
