"""Milestone 2: Separating BookTitle from physical BookCopy entities."""

from dataclasses import dataclass
from enum import StrEnum


class CopyStatus(StrEnum):
    AVAILABLE = "available"
    CHECKED_OUT = "checked_out"
    REPAIR = "repair"


@dataclass(frozen=True, slots=True)
class Isbn:
    digits: str

    def __post_init__(self) -> None:
        cleaned = self.digits.replace("-", "").replace(" ", "")
        if len(cleaned) != 13 or not cleaned.isdigit():
            raise ValueError(f"ISBN-13 must have 13 digits: {self.digits!r}")
        checksum = sum(
            int(ch) * (1 if idx % 2 == 0 else 3)
            for idx, ch in enumerate(cleaned)
        )
        if checksum % 10 != 0:
            raise ValueError(f"Invalid ISBN-13 checksum: {self.digits!r}")
        object.__setattr__(self, "digits", cleaned)

    def formatted(self) -> str:
        d = self.digits
        return f"{d[:3]}-{d[3]}-{d[4:7]}-{d[7:12]}-{d[12]}"


@dataclass(frozen=True, slots=True)
class BookTitle:
    isbn: Isbn
    title: str
    author: str

    def __post_init__(self) -> None:
        if not self.title.strip() or not self.author.strip():
            raise ValueError("BookTitle requires non-blank title and author.")


class BookCopy:
    """Physical barcoded copy tracked by stable copy_id identity."""

    def __init__(self, copy_id: str, isbn: Isbn, shelf: str) -> None:
        if not copy_id.strip():
            raise ValueError("copy_id must not be blank.")
        self.copy_id = copy_id.strip()
        self.isbn = isbn
        self.shelf = shelf.strip()
        self.status = CopyStatus.AVAILABLE
        self.borrower_id: str | None = None

    def mark_checked_out(self, member_id: str) -> None:
        if self.status is not CopyStatus.AVAILABLE:
            raise ValueError(
                f"Copy {self.copy_id} is {self.status.value}, not available."
            )
        self.status = CopyStatus.CHECKED_OUT
        self.borrower_id = member_id

    def mark_returned(self) -> None:
        if self.status is not CopyStatus.CHECKED_OUT:
            raise ValueError(f"Copy {self.copy_id} is not checked out.")
        self.status = CopyStatus.AVAILABLE
        self.borrower_id = None


def main() -> None:
    isbn = Isbn("978-4-000-00101-4")
    title = BookTitle(isbn, "Systems Design in Python", "Aoi Takahashi")
    c1 = BookCopy("CP-A1", isbn, "CS-101")
    c2 = BookCopy("CP-A2", isbn, "CS-101")
    c1.mark_checked_out("M-101")
    print(
        f"{title.title}: {c1.copy_id}={c1.status}, {c2.copy_id}={c2.status}"
    )


if __name__ == "__main__":
    main()
