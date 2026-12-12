"""Contrasting Entity identity (BookCopy) vs Value Object equality."""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True, slots=True)
class LoanWindow:
    start_date: date
    due_date: date

    @classmethod
    def standard_two_weeks(cls, start_date: date) -> LoanWindow:
        return cls(start_date, start_date + timedelta(days=14))


class BookCopy:
    """Entity: identity is copy_id, even if two copies share an ISBN."""

    def __init__(self, copy_id: str, isbn: str) -> None:
        self.copy_id = copy_id
        self.isbn = isbn
        self.checked_out = False

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BookCopy):
            return NotImplemented
        return self.copy_id == other.copy_id

    def __hash__(self) -> int:
        return hash(self.copy_id)


def main() -> None:
    copy_a1 = BookCopy("CP-A1", "9784000001014")
    copy_a2 = BookCopy("CP-A2", "9784000001014")
    print("Two copies equal?", copy_a1 == copy_a2)

    w1 = LoanWindow.standard_two_weeks(date(2026, 4, 1))
    w2 = LoanWindow(date(2026, 4, 1), date(2026, 4, 15))
    print("Two LoanWindows equal?", w1 == w2)


if __name__ == "__main__":
    main()
