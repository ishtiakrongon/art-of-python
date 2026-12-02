"""Guided Project — Complete Reference: Composable Notification Formatter.

Compares two approaches side by side:
1. Cooperative diamond Mixins (`UrgentMixinFormatter`) using C3 MRO & super().
2. Explicit Composition Pipeline (`NotificationPipeline`) built from small,
   stateless/configurable `TextTransform` steps — easy to reorder, extend,
   and test without inheritance coupling.
"""

from __future__ import annotations

from typing import override

# --- Part 1: Cooperative Diamond Mixin Implementation ---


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


class UrgentMixinFormatter(TimestampMixin, PrefixMixin):
    prefix = "[URGENT]"
    timestamp = "09:15"


def mro_names(cls: type) -> list[str]:
    return [c.__name__ for c in cls.__mro__]


# --- Part 2: Clean Composition Pipeline Implementation ---


class TextTransform:
    """Single focused formatting step in a notification pipeline."""

    def transform(self, text: str) -> str:
        return text


class CollapseWhitespaceTransform(TextTransform):
    @override
    def transform(self, text: str) -> str:
        return " ".join(text.split())


class UppercaseTransform(TextTransform):
    @override
    def transform(self, text: str) -> str:
        return text.upper()


class PrefixTransform(TextTransform):
    def __init__(self, prefix: str) -> None:
        if not prefix.strip():
            raise ValueError("prefix must not be empty.")
        self.prefix = prefix.strip()

    @override
    def transform(self, text: str) -> str:
        return f"{self.prefix} {text}"


class TimestampTransform(TextTransform):
    def __init__(self, label: str) -> None:
        if not label.strip():
            raise ValueError("timestamp label must not be empty.")
        self.label = label.strip()

    @override
    def transform(self, text: str) -> str:
        return f"({self.label}) {text}"


class TruncateTransform(TextTransform):
    def __init__(self, max_length: int) -> None:
        if max_length < 4:
            raise ValueError("max_length must be at least 4.")
        self.max_length = max_length

    @override
    def transform(self, text: str) -> str:
        if len(text) <= self.max_length:
            return text
        return text[: self.max_length - 3] + "..."


class NotificationPipeline:
    """Runs an explicit, ordered sequence of TextTransform steps."""

    def __init__(self, steps: list[TextTransform]) -> None:
        self._steps: list[TextTransform] = list(steps)

    def format_message(self, message: str) -> str:
        current = message
        for step in self._steps:
            current = step.transform(current)
        return current

    def step_names(self) -> tuple[str, ...]:
        return tuple(type(step).__name__ for step in self._steps)


def main() -> None:
    raw = "   Room   305   needs   fresh   linens   immediately   "

    mixin_fmt = UrgentMixinFormatter()
    mixin_out = mixin_fmt.format_message(raw)

    pipeline = NotificationPipeline(
        [
            CollapseWhitespaceTransform(),
            PrefixTransform("[URGENT]"),
            TimestampTransform("09:15"),
            TruncateTransform(44),
        ]
    )
    pipe_out = pipeline.format_message(raw)

    print("MIXIN MRO: ", " -> ".join(mro_names(UrgentMixinFormatter)))
    print("MIXIN OUT: ", mixin_out)
    print("BASE CALLS:", mixin_fmt.base_calls)
    print("PIPE STEPS:", " -> ".join(pipeline.step_names()))
    print("PIPE OUT:  ", pipe_out)


if __name__ == "__main__":
    main()
