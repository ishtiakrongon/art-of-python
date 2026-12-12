"""Minimal collaboration matching the Checkout UML Sequence Diagram."""

from dataclasses import dataclass, field


@dataclass(slots=True)
class ShelfCopy:
    copy_id: str
    available: bool = True

    def mark_loaned(self) -> None:
        if not self.available:
            raise ValueError(f"{self.copy_id} is already checked out.")
        self.available = False


@dataclass(slots=True)
class Patron:
    member_id: str
    active_copies: list[str] = field(default_factory=list)
    max_loans: int = 5

    def can_borrow(self) -> bool:
        return len(self.active_copies) < self.max_loans

    def record_loan(self, copy_id: str) -> None:
        if not self.can_borrow():
            raise ValueError(f"{self.member_id} reached loan limit.")
        self.active_copies.append(copy_id)


def checkout_copy(patron: Patron, copy: ShelfCopy) -> str:
    if not patron.can_borrow():
        raise ValueError("Patron has reached maximum active loans.")
    copy.mark_loaned()
    patron.record_loan(copy.copy_id)
    return f"Loaned {copy.copy_id} to {patron.member_id}"


def main() -> None:
    patron = Patron("M-201")
    copy = ShelfCopy("CP-A1")
    print(checkout_copy(patron, copy))


if __name__ == "__main__":
    main()
