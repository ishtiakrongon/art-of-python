"""Guided Project — Milestone 1: Core LibraryCard with quota tracking."""

from typing import ClassVar


class LibraryCard:
    default_max_books: ClassVar[int] = 3

    def __init__(
        self,
        card_id: str,
        member_name: str,
        max_books: int | None = None,
    ) -> None:
        if not card_id.strip():
            raise ValueError("card_id must not be empty.")
        if not member_name.strip():
            raise ValueError("member_name must not be empty.")

        quota = self.default_max_books if max_books is None else max_books
        if quota <= 0:
            raise ValueError("max_books must be positive.")

        self.card_id = card_id.strip().upper()
        self.member_name = member_name.strip()
        self.max_books = quota
        self.borrowed_books: list[str] = []

    def remaining_quota(self) -> int:
        return self.max_books - len(self.borrowed_books)

    def borrow(self, book_code: str) -> None:
        code = book_code.strip().upper()
        if not code:
            raise ValueError("book_code must not be empty.")
        if code in self.borrowed_books:
            raise ValueError(f"Book {code} is already checked out.")
        if self.remaining_quota() <= 0:
            raise ValueError("Borrow quota reached.")
        self.borrowed_books.append(code)

    def return_book(self, book_code: str) -> None:
        code = book_code.strip().upper()
        if code not in self.borrowed_books:
            raise ValueError(f"Book {code} is not checked out on this card.")
        self.borrowed_books.remove(code)


def main() -> None:
    card = LibraryCard("lib-101", "Hana Sato", max_books=2)
    card.borrow("py-101")
    card.borrow("oop-202")
    print(f"{card.card_id} ({card.member_name}): {card.borrowed_books}")
    print(f"Remaining quota: {card.remaining_quota()}")
    card.return_book("PY-101")
    print(
        f"After return: {card.borrowed_books} (left={card.remaining_quota()})"
    )


if __name__ == "__main__":
    main()
