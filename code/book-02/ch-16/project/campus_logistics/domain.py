"""Pure domain models, value objects, and state machine for Campus Logistics.

Zero imports from json, pathlib, CLI, or concrete persistence adapters.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class LogisticsError(Exception):
    """Base domain exception for the Campus Logistics package."""


class InvalidIsbnError(LogisticsError):
    """Raised when an ISBN-13 value fails normalization or validation."""


class InvalidStateTransitionError(LogisticsError):
    """Raised when a BookCopy attempts an illegal LoanState transition."""


class CopyNotFoundError(LogisticsError):
    """Raised when a copy_id cannot be located in the catalog."""


class DuplicateCopyError(LogisticsError):
    """Raised when registering a copy_id that already exists."""


class RouteNotFoundError(LogisticsError):
    """Raised when no campus transfer route connects two branches."""


class PersistenceError(LogisticsError):
    """Raised when a storage adapter encounters unreadable or corrupt data."""


class LoanState(StrEnum):
    """Explicit lifecycle states for a physical library book copy."""

    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    LOANED = "LOANED"
    IN_TRANSIT = "IN_TRANSIT"


ALLOWED_TRANSITIONS: dict[LoanState, frozenset[LoanState]] = {
    LoanState.AVAILABLE: frozenset(
        {LoanState.RESERVED, LoanState.LOANED, LoanState.IN_TRANSIT}
    ),
    LoanState.RESERVED: frozenset({LoanState.LOANED, LoanState.AVAILABLE}),
    LoanState.LOANED: frozenset({LoanState.IN_TRANSIT, LoanState.AVAILABLE}),
    LoanState.IN_TRANSIT: frozenset({LoanState.AVAILABLE}),
}


@dataclass(frozen=True, slots=True)
class Isbn:
    """Immutable ISBN-13 value object normalized to 13 ASCII digits."""

    digits: str

    def __post_init__(self) -> None:
        cleaned = self.digits.replace("-", "").replace(" ", "").strip()
        if (
            len(cleaned) != 13
            or not cleaned.isdigit()
            or not cleaned.startswith(("978", "979"))
        ):
            raise InvalidIsbnError(
                f"Invalid ISBN-13 {self.digits!r}: expected 13 digits "
                "starting with 978 or 979."
            )
        object.__setattr__(self, "digits", cleaned)

    @property
    def formatted(self) -> str:
        d = self.digits
        return f"{d[:3]}-{d[3]}-{d[4:7]}-{d[7:12]}-{d[12]}"

    def __str__(self) -> str:
        return self.formatted


@dataclass(frozen=True, slots=True)
class CampusBranch:
    """Immutable campus library branch descriptor."""

    code: str
    name: str
    building: str


@dataclass(frozen=True, slots=True)
class DeliveryRequest:
    """Immutable record of a routed inter-branch book transfer."""

    request_id: str
    copy_id: str
    origin_branch: str
    destination_branch: str
    route: tuple[str, ...]
    total_minutes: int


class BookCopy:
    """Stateful physical library copy with guarded lifecycle transitions."""

    __slots__ = (
        "_copy_id",
        "_isbn",
        "_title",
        "_author",
        "_branch_code",
        "_state",
        "_borrower",
        "_transit_destination",
    )

    def __init__(
        self,
        copy_id: str,
        isbn: Isbn,
        title: str,
        author: str,
        branch_code: str,
        *,
        state: LoanState = LoanState.AVAILABLE,
        borrower: str | None = None,
        transit_destination: str | None = None,
    ) -> None:
        clean_id = copy_id.strip()
        clean_title = title.strip()
        clean_author = author.strip()
        clean_branch = branch_code.strip().upper()
        if not clean_id:
            raise ValueError("copy_id must not be blank.")
        if not clean_title:
            raise ValueError("title must not be blank.")
        if not clean_author:
            raise ValueError("author must not be blank.")
        if not clean_branch:
            raise ValueError("branch_code must not be blank.")

        self._copy_id = clean_id
        self._isbn = isbn
        self._title = clean_title
        self._author = clean_author
        self._branch_code = clean_branch
        self._state = state
        self._borrower = borrower
        self._transit_destination = transit_destination

    @property
    def copy_id(self) -> str:
        return self._copy_id

    @property
    def isbn(self) -> Isbn:
        return self._isbn

    @property
    def title(self) -> str:
        return self._title

    @property
    def author(self) -> str:
        return self._author

    @property
    def branch_code(self) -> str:
        return self._branch_code

    @property
    def state(self) -> LoanState:
        return self._state

    @property
    def borrower(self) -> str | None:
        return self._borrower

    @property
    def transit_destination(self) -> str | None:
        return self._transit_destination

    def _transition_to(self, target: LoanState) -> None:
        allowed = ALLOWED_TRANSITIONS[self._state]
        if target not in allowed:
            raise InvalidStateTransitionError(
                f"Copy {self._copy_id}: cannot transition "
                f"{self._state.value} -> {target.value}."
            )
        self._state = target

    def reserve(self, borrower: str) -> None:
        """Hold an AVAILABLE copy for a specific campus borrower."""
        clean_borrower = borrower.strip()
        if not clean_borrower:
            raise ValueError("borrower must not be blank.")
        self._transition_to(LoanState.RESERVED)
        self._borrower = clean_borrower

    def cancel_reservation(self) -> None:
        """Release a RESERVED copy back to AVAILABLE."""
        if self._state != LoanState.RESERVED:
            raise InvalidStateTransitionError(
                f"Copy {self._copy_id}: only RESERVED copies can be "
                "cancelled."
            )
        self._transition_to(LoanState.AVAILABLE)
        self._borrower = None

    def checkout(self, borrower: str) -> None:
        """Loan an AVAILABLE or matching RESERVED copy to a borrower."""
        clean_borrower = borrower.strip()
        if not clean_borrower:
            raise ValueError("borrower must not be blank.")
        if (
            self._state == LoanState.RESERVED
            and self._borrower is not None
            and self._borrower != clean_borrower
        ):
            raise InvalidStateTransitionError(
                f"Copy {self._copy_id} is reserved for {self._borrower!r}, "
                f"not {clean_borrower!r}."
            )
        self._transition_to(LoanState.LOANED)
        self._borrower = clean_borrower

    def dispatch_transfer(self, destination_branch: str) -> None:
        """Dispatch an AVAILABLE or returned LOANED copy to another branch."""
        dest = destination_branch.strip().upper()
        if not dest:
            raise ValueError("destination_branch must not be blank.")
        if dest == self._branch_code:
            raise InvalidStateTransitionError(
                f"Copy {self._copy_id} is already at branch {dest}."
            )
        self._transition_to(LoanState.IN_TRANSIT)
        self._borrower = None
        self._transit_destination = dest

    def receive_transfer(self) -> None:
        """Arrive at destination branch and return to AVAILABLE shelf."""
        if (
            self._state != LoanState.IN_TRANSIT
            or self._transit_destination is None
        ):
            raise InvalidStateTransitionError(
                f"Copy {self._copy_id} is not currently IN_TRANSIT."
            )
        destination = self._transit_destination
        self._transition_to(LoanState.AVAILABLE)
        self._branch_code = destination
        self._transit_destination = None

    def return_to_shelf(self) -> None:
        """Return a LOANED copy to its current branch shelf."""
        if self._state != LoanState.LOANED:
            raise InvalidStateTransitionError(
                f"Copy {self._copy_id}: only LOANED copies can be returned."
            )
        self._transition_to(LoanState.AVAILABLE)
        self._borrower = None

    def to_record(self) -> dict[str, str | None]:
        """Convert to a pure Python dict (no json dependency here)."""
        return {
            "copy_id": self._copy_id,
            "isbn": self._isbn.digits,
            "title": self._title,
            "author": self._author,
            "branch_code": self._branch_code,
            "state": self._state.value,
            "borrower": self._borrower,
            "transit_destination": self._transit_destination,
        }

    @classmethod
    def from_record(cls, raw: dict[str, object]) -> BookCopy:
        """Reconstruct and validate a BookCopy from a plain mapping."""
        try:
            copy_id = str(raw["copy_id"])
            isbn = Isbn(str(raw["isbn"]))
            title = str(raw["title"])
            author = str(raw["author"])
            branch_code = str(raw["branch_code"])
            state = LoanState(str(raw["state"]))
        except (KeyError, ValueError, InvalidIsbnError) as exc:
            raise ValueError(f"Invalid book copy record: {exc}") from exc

        raw_borrower = raw.get("borrower")
        raw_dest = raw.get("transit_destination")
        borrower = str(raw_borrower) if raw_borrower is not None else None
        transit_dest = str(raw_dest) if raw_dest is not None else None

        return cls(
            copy_id=copy_id,
            isbn=isbn,
            title=title,
            author=author,
            branch_code=branch_code,
            state=state,
            borrower=borrower,
            transit_destination=transit_dest,
        )

    def __repr__(self) -> str:
        return (
            f"BookCopy(copy_id={self._copy_id!r}, "
            f"branch={self._branch_code!r}, state={self._state.value!r})"
        )
