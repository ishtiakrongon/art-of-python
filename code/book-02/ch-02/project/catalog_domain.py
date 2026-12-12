"""Complete Reference: Library Catalog Domain Model & Aggregate Root."""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum


class CatalogError(Exception):
    """Base exception for library catalog domain rule violations."""


class DuplicateCopyError(CatalogError):
    """Raised when registering a barcode copy_id that already exists."""


class UnknownEntityError(CatalogError):
    """Raised when referencing an unregistered ISBN, copy, or member."""


class CopyUnavailableError(CatalogError):
    """Raised when attempting to check out an unavailable physical copy."""


class LoanLimitExceededError(CatalogError):
    """Raised when a member already holds the maximum allowed active loans."""


class CopyStatus(StrEnum):
    AVAILABLE = "available"
    CHECKED_OUT = "checked_out"
    REPAIR = "repair"


@dataclass(frozen=True, slots=True)
class Isbn:
    """Self-validating, hyphen-insensitive ISBN-13 Value Object."""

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
class LoanWindow:
    """Immutable borrowing window Value Object."""

    borrowed_on: date
    due_on: date

    def __post_init__(self) -> None:
        if self.due_on <= self.borrowed_on:
            raise ValueError("due_on must be strictly after borrowed_on.")

    @classmethod
    def standard(cls, borrowed_on: date, days: int = 14) -> LoanWindow:
        if days <= 0:
            raise ValueError("Loan period days must be positive.")
        return cls(borrowed_on, borrowed_on + timedelta(days=days))

    def is_overdue(self, today: date) -> bool:
        return today > self.due_on


@dataclass(frozen=True, slots=True)
class BookTitle:
    """Bibliographic work identified by its ISBN."""

    isbn: Isbn
    title: str
    author: str

    def __post_init__(self) -> None:
        if not self.title.strip() or not self.author.strip():
            raise ValueError("BookTitle requires non-blank title and author.")


@dataclass(frozen=True, slots=True)
class LoanRecord:
    """Snapshot of an active loan linking copy_id, member_id, and dates."""

    copy_id: str
    member_id: str
    window: LoanWindow


class BookCopy:
    """Physical copy Entity tracked by unique barcode copy_id."""

    def __init__(self, copy_id: str, isbn: Isbn, shelf: str) -> None:
        if not copy_id.strip() or not shelf.strip():
            raise ValueError("copy_id and shelf must not be blank.")
        self.copy_id = copy_id.strip()
        self.isbn = isbn
        self.shelf = shelf.strip()
        self.status = CopyStatus.AVAILABLE
        self.borrower_id: str | None = None

    def mark_checked_out(self, member_id: str) -> None:
        if self.status is not CopyStatus.AVAILABLE:
            raise CopyUnavailableError(
                f"Copy {self.copy_id} is {self.status.value}, not available."
            )
        self.status = CopyStatus.CHECKED_OUT
        self.borrower_id = member_id

    def mark_returned(self) -> None:
        if self.status is not CopyStatus.CHECKED_OUT:
            raise CopyUnavailableError(
                f"Copy {self.copy_id} is not checked out."
            )
        self.status = CopyStatus.AVAILABLE
        self.borrower_id = None

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BookCopy):
            return NotImplemented
        return self.copy_id == other.copy_id

    def __hash__(self) -> int:
        return hash(self.copy_id)


class Member:
    """Library patron Entity with a 0..5 active loan multiplicity guard."""

    MAX_ACTIVE_LOANS = 5

    def __init__(self, member_id: str, name: str) -> None:
        if not member_id.strip() or not name.strip():
            raise ValueError("member_id and name must not be blank.")
        self.member_id = member_id.strip()
        self.name = name.strip()
        self._active_loans: dict[str, LoanRecord] = {}

    @property
    def active_loan_count(self) -> int:
        return len(self._active_loans)

    def can_borrow(self) -> bool:
        return self.active_loan_count < self.MAX_ACTIVE_LOANS

    def active_copy_ids(self) -> tuple[str, ...]:
        return tuple(self._active_loans.keys())

    def attach_loan(self, loan: LoanRecord) -> None:
        if not self.can_borrow():
            raise LoanLimitExceededError(
                f"Member {self.member_id} reached max "
                f"{self.MAX_ACTIVE_LOANS} active loans."
            )
        self._active_loans[loan.copy_id] = loan

    def detach_loan(self, copy_id: str) -> LoanRecord:
        if copy_id not in self._active_loans:
            raise UnknownEntityError(
                f"Member {self.member_id} has no active loan for {copy_id!r}."
            )
        return self._active_loans.pop(copy_id)


class LibraryCatalog:
    """Aggregate root indexing titles by ISBN and physical copies by ID."""

    def __init__(self) -> None:
        self._titles_by_isbn: dict[Isbn, BookTitle] = {}
        self._copies_by_id: dict[str, BookCopy] = {}
        self._copy_ids_by_isbn: dict[Isbn, list[str]] = {}
        self._members_by_id: dict[str, Member] = {}

    def register_title(self, book_title: BookTitle) -> None:
        self._titles_by_isbn[book_title.isbn] = book_title
        self._copy_ids_by_isbn.setdefault(book_title.isbn, [])

    def register_copy(self, copy: BookCopy) -> None:
        if copy.isbn not in self._titles_by_isbn:
            raise UnknownEntityError(
                f"Register title before adding copy for {copy.isbn.digits}."
            )
        if copy.copy_id in self._copies_by_id:
            raise DuplicateCopyError(
                f"Copy ID {copy.copy_id!r} already exists in catalog."
            )
        self._copies_by_id[copy.copy_id] = copy
        self._copy_ids_by_isbn[copy.isbn].append(copy.copy_id)

    def register_member(self, member: Member) -> None:
        self._members_by_id[member.member_id] = member

    def find_title(self, isbn: Isbn) -> BookTitle | None:
        return self._titles_by_isbn.get(isbn)

    def find_copy(self, copy_id: str) -> BookCopy | None:
        return self._copies_by_id.get(copy_id)

    def available_copies(self, isbn: Isbn) -> list[BookCopy]:
        return [
            self._copies_by_id[cid]
            for cid in self._copy_ids_by_isbn.get(isbn, ())
            if self._copies_by_id[cid].status is CopyStatus.AVAILABLE
        ]

    def checkout_copy(
        self,
        copy_id: str,
        member_id: str,
        borrowed_on: date,
        days: int = 14,
    ) -> LoanRecord:
        copy = self._copies_by_id.get(copy_id)
        if copy is None:
            raise UnknownEntityError(f"Unknown copy ID: {copy_id!r}")
        member = self._members_by_id.get(member_id)
        if member is None:
            raise UnknownEntityError(f"Unknown member ID: {member_id!r}")
        if not member.can_borrow():
            raise LoanLimitExceededError(
                f"Member {member_id} reached max "
                f"{member.MAX_ACTIVE_LOANS} active loans."
            )

        window = LoanWindow.standard(borrowed_on, days=days)
        loan = LoanRecord(copy_id=copy_id, member_id=member_id, window=window)
        copy.mark_checked_out(member_id)
        member.attach_loan(loan)
        return loan

    def return_copy(self, copy_id: str) -> LoanRecord:
        copy = self._copies_by_id.get(copy_id)
        if copy is None:
            raise UnknownEntityError(f"Unknown copy ID: {copy_id!r}")
        if copy.borrower_id is None:
            raise CopyUnavailableError(f"Copy {copy_id!r} is not on loan.")
        member = self._members_by_id[copy.borrower_id]
        loan = member.detach_loan(copy_id)
        copy.mark_returned()
        return loan


def render_catalog_summary(catalog: LibraryCatalog, isbns: list[Isbn]) -> str:
    rows = ["LIBRARY CATALOG INVENTORY", "-" * 58]
    for isbn in isbns:
        title = catalog.find_title(isbn)
        if title is None:
            continue
        avail = len(catalog.available_copies(isbn))
        rows.append(f"{isbn.formatted()} | {title.title:<26} | {avail} avail")
    return "\n".join(rows)


def main() -> None:
    catalog = LibraryCatalog()
    isbn_sys = Isbn("978-4-000-00101-4")
    isbn_alg = Isbn("978-4-000-00202-8")

    catalog.register_title(
        BookTitle(isbn_sys, "Systems Design in Python", "Aoi Takahashi")
    )
    catalog.register_title(
        BookTitle(isbn_alg, "Practical Algorithms", "Kenji Watanabe")
    )
    catalog.register_copy(BookCopy("CP-A1", isbn_sys, "CS-101"))
    catalog.register_copy(BookCopy("CP-A2", isbn_sys, "CS-101"))
    catalog.register_copy(BookCopy("CP-B1", isbn_alg, "CS-204"))
    catalog.register_member(Member("M-101", "Hana Sato"))

    loan = catalog.checkout_copy("CP-A1", "M-101", date(2026, 4, 1))
    print(
        f"Checked out {loan.copy_id} to {loan.member_id} "
        f"(due {loan.window.due_on})"
    )
    print()
    print(render_catalog_summary(catalog, [isbn_sys, isbn_alg]))


if __name__ == "__main__":
    main()
