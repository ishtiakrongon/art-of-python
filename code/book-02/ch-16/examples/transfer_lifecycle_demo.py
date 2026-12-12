"""Focused demo: Isbn value object & explicit BookCopy state transitions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class LoanState(StrEnum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    LOANED = "LOANED"
    IN_TRANSIT = "IN_TRANSIT"


ALLOWED: dict[LoanState, frozenset[LoanState]] = {
    LoanState.AVAILABLE: frozenset(
        {LoanState.RESERVED, LoanState.LOANED, LoanState.IN_TRANSIT}
    ),
    LoanState.RESERVED: frozenset({LoanState.LOANED, LoanState.AVAILABLE}),
    LoanState.LOANED: frozenset({LoanState.IN_TRANSIT, LoanState.AVAILABLE}),
    LoanState.IN_TRANSIT: frozenset({LoanState.AVAILABLE}),
}


@dataclass(frozen=True, slots=True)
class Isbn:
    digits: str

    def __post_init__(self) -> None:
        cleaned = self.digits.replace("-", "").strip()
        if len(cleaned) != 13 or not cleaned.isdigit():
            raise ValueError(f"Invalid ISBN-13: {self.digits!r}")
        object.__setattr__(self, "digits", cleaned)


def can_transition(current: LoanState, target: LoanState) -> bool:
    return target in ALLOWED[current]


if __name__ == "__main__":
    isbn = Isbn("978-0-00-000101-1")
    print(f"Normalized ISBN: {isbn.digits}")
    print(
        "AVAILABLE -> RESERVED:",
        can_transition(LoanState.AVAILABLE, LoanState.RESERVED),
    )
    print(
        "IN_TRANSIT -> LOANED:",
        can_transition(LoanState.IN_TRANSIT, LoanState.LOANED),
    )
