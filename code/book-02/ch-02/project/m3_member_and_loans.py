"""Milestone 3: Adding Member entity, LoanWindow value object & loan cap."""

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True, slots=True)
class LoanWindow:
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
class LoanRecord:
    copy_id: str
    member_id: str
    window: LoanWindow


class Member:
    """Library patron entity enforcing the 5-active-loan multiplicity cap."""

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

    def add_loan(self, loan: LoanRecord) -> None:
        if not self.can_borrow():
            raise ValueError(
                f"Member {self.member_id} reached max "
                f"{self.MAX_ACTIVE_LOANS} active loans."
            )
        if loan.copy_id in self._active_loans:
            raise ValueError(f"Copy {loan.copy_id} already loaned to member.")
        self._active_loans[loan.copy_id] = loan

    def remove_loan(self, copy_id: str) -> LoanRecord:
        if copy_id not in self._active_loans:
            raise ValueError(f"No active loan for copy {copy_id!r}.")
        return self._active_loans.pop(copy_id)


def main() -> None:
    member = Member("M-101", "Hana Sato")
    window = LoanWindow.standard(date(2026, 4, 1))
    member.add_loan(LoanRecord("CP-A1", member.member_id, window))
    print(
        f"{member.name} ({member.member_id}): "
        f"{member.active_loan_count}/{member.MAX_ACTIVE_LOANS} active loans"
    )


if __name__ == "__main__":
    main()
