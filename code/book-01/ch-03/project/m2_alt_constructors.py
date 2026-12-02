"""Guided Project — Milestone 2: Subclass-safe @classmethod constructors."""

from typing import ClassVar, Self


def normalize_code(raw: str, label: str) -> str:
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

    def remaining_quota(self) -> int:
        return self.max_books - len(self.borrowed_books)

    def borrow(self, book_code: str) -> None:
        code = normalize_code(book_code, "book_code")
        if code in self.borrowed_books:
            raise ValueError(f"Book {code} is already checked out.")
        if self.remaining_quota() <= 0:
            raise ValueError("Borrow quota reached.")
        self.borrowed_books.append(code)


class JuniorLibraryCard(LibraryCard):
    default_max_books: ClassVar[int] = 2


def main() -> None:
    hana = LibraryCard.from_dict(
        {"card_id": "LIB-101", "member_name": "Hana Sato", "max_books": 4}
    )
    sora = JuniorLibraryCard.from_csv_line("LIB-202, Sora Ito")
    print(f"{type(hana).__name__}: {hana.card_id} quota={hana.max_books}")
    print(f"{type(sora).__name__}: {sora.card_id} quota={sora.max_books}")


if __name__ == "__main__":
    main()
