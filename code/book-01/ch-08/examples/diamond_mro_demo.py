"""Chapter 8 Example: Cooperative super() & C3 MRO in a diamond hierarchy."""

from typing import override


class BaseFormatter:
    def __init__(self) -> None:
        self.trace: list[str] = []

    def format_text(self, message: str) -> str:
        self.trace.append("BaseFormatter")
        return message.strip()


class UppercaseMixin(BaseFormatter):
    @override
    def format_text(self, message: str) -> str:
        self.trace.append("UppercaseMixin")
        # super() delegates to the NEXT class in type(self).__mro__!
        return super().format_text(message).upper()


class BracketMixin(BaseFormatter):
    @override
    def format_text(self, message: str) -> str:
        self.trace.append("BracketMixin")
        return f"[{super().format_text(message)}]"


class AlertFormatter(BracketMixin, UppercaseMixin):
    """Diamond leaf: inherits from BracketMixin, then UppercaseMixin."""


def mro_names(cls: type) -> list[str]:
    return [c.__name__ for c in cls.__mro__]


def main() -> None:
    fmt = AlertFormatter()
    result = fmt.format_text("  room 201 ready  ")
    print("MRO:", " -> ".join(mro_names(AlertFormatter)))
    print("Call trace:", fmt.trace)
    print("Result:", result)


if __name__ == "__main__":
    main()
