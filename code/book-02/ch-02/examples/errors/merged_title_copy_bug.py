"""Intentional Bug: Merging BookTitle and BookCopy breaks multi-copy stock."""

from dataclasses import dataclass


@dataclass
class MergedBook:
    isbn: str
    title: str
    checked_out_by: str | None = None


class BrokenLibrary:
    def __init__(self) -> None:
        # BUG: Keying a merged Book by ISBN means the library can only ever
        # represent ONE physical copy per ISBN!
        self.books: dict[str, MergedBook] = {}

    def add_book(self, isbn: str, title: str) -> None:
        self.books[isbn] = MergedBook(isbn=isbn, title=title)

    def checkout(self, isbn: str, member_id: str) -> None:
        book = self.books[isbn]
        if book.checked_out_by is not None:
            raise ValueError(f"All copies of {book.title!r} unavailable!")
        book.checked_out_by = member_id


def trigger_bug() -> None:
    lib = BrokenLibrary()
    # Library buys 3 physical copies of the same title...
    for _ in range(3):
        lib.add_book("9784000001014", "Systems Design in Python")

    # Member 1 checks out copy #1
    lib.checkout("9784000001014", "M-101")
    # Member 2 should easily get copy #2 — instead it crashes!
    lib.checkout("9784000001014", "M-102")


if __name__ == "__main__":
    trigger_bug()
