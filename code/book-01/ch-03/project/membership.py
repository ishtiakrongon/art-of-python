"""Guided Project — Complete Reference: Library Membership Card System.

Demonstrates bound instance methods, subclass-safe @classmethod alternative
constructors returning `typing.Self`, clean module-level helper functions,
and O(1) maintained checkout statistics.
"""

from typing import ClassVar, Self


def normalize_code(raw: str, label: str) -> str:
    """Clean and uppercase an identifier code; reject empty inputs."""
    cleaned = raw.strip().upper()
    if not cleaned:
        raise ValueError(f"{label} must not be empty.")
    return cleaned


class LibraryCard:
    default_max_books: ClassVar[int] = 3

    def __init__(
        self,
        card_id: str,
        member_name: str,
        max_books: int | None = None,
    ) -> None:
        cleaned_id = normalize_code(card_id, "card_id")
        if not member_name.strip():
            raise ValueError("member_name must not be empty.")

        quota = self.default_max_books if max_books is None else max_books
        if quota <= 0:
            raise ValueError("max_books must be positive.")

        self.card_id = cleaned_id
        self.member_name = member_name.strip()
        self.max_books = quota
        self.borrowed_books: list[str] = []
        self.lifetime_checkouts: int = 0

    @classmethod
    def from_dict(cls, payload: dict[str, str | int]) -> Self:
        if "card_id" not in payload or "member_name" not in payload:
            raise ValueError("Payload requires 'card_id' and 'member_name'.")
        max_books = (
            int(payload["max_books"]) if "max_books" in payload else None
        )
        return cls(
            card_id=str(payload["card_id"]),
            member_name=str(payload["member_name"]),
            max_books=max_books,
        )

    @classmethod
    def from_csv_line(cls, line: str) -> Self:
        parts = [part.strip() for part in line.split(",")]
        if len(parts) not in (2, 3):
            raise ValueError("CSV line must have 2 or 3 fields.")
        max_books = int(parts[2]) if len(parts) == 3 and parts[2] else None
        return cls(
            card_id=parts[0], member_name=parts[1], max_books=max_books
        )

    def active_count(self) -> int:
        return len(self.borrowed_books)

    def remaining_quota(self) -> int:
        return self.max_books - len(self.borrowed_books)

    def has_borrowed(self, book_code: str) -> bool:
        return normalize_code(book_code, "book_code") in self.borrowed_books

    def borrow(self, book_code: str) -> None:
        code = normalize_code(book_code, "book_code")
        if code in self.borrowed_books:
            raise ValueError(f"Book {code} is already checked out.")
        if self.remaining_quota() <= 0:
            raise ValueError(
                f"Borrow quota reached ({self.max_books}/{self.max_books})."
            )
        self.borrowed_books.append(code)
        self.lifetime_checkouts += 1

    def return_book(self, book_code: str) -> None:
        code = normalize_code(book_code, "book_code")
        if code not in self.borrowed_books:
            raise ValueError(f"Book {code} is not checked out on this card.")
        self.borrowed_books.remove(code)

    def format_status(self) -> str:
        books_text = (
            ", ".join(self.borrowed_books)
            if self.borrowed_books
            else "(none)"
        )
        return (
            f"{self.card_id:<7} | {self.member_name:<12} | "
            f"{self.active_count()}/{self.max_books} out | "
            f"total={self.lifetime_checkouts:<2} | {books_text}"
        )


class JuniorLibraryCard(LibraryCard):
    """Youth membership with a smaller default quota."""

    default_max_books: ClassVar[int] = 2


def total_active_loans(cards: list[LibraryCard]) -> int:
    return sum(card.active_count() for card in cards)


def render_circulation_report(cards: list[LibraryCard]) -> str:
    divider = "-" * 66
    lines = ["CITY LIBRARY — ACTIVE CIRCULATION SUMMARY", divider]
    for card in cards:
        lines.append(card.format_status())
    lines.append(divider)
    lines.append(
        f"MEMBERS: {len(cards)} | ACTIVE LOANS: {total_active_loans(cards)}"
    )
    return "\n".join(lines)


def main() -> None:
    hana = LibraryCard.from_dict(
        {"card_id": "LIB-101", "member_name": "Hana Sato", "max_books": 4}
    )
    kenji = LibraryCard.from_csv_line("LIB-102, Kenji Mori, 3")
    sora = JuniorLibraryCard.from_csv_line("LIB-203, Sora Ito")

    hana.borrow("PY-101")
    hana.borrow("OOP-204")
    hana.return_book("PY-101")
    hana.borrow("SQL-301")

    kenji.borrow("NET-110")

    sora.borrow("KID-001")
    sora.borrow("KID-002")

    print(render_circulation_report([hana, kenji, sora]))


if __name__ == "__main__":
    main()
