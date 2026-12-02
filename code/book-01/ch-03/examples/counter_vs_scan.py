"""Compare O(n) event-log scan vs. O(1) maintained active counter."""


class EventLogCard:
    """Counts active loans by scanning the full checkout/return log: O(n)."""

    def __init__(self, card_id: str) -> None:
        self.card_id = card_id
        self.events: list[tuple[str, str]] = []  # ("OUT"|"IN", book_code)

    def borrow(self, book_code: str) -> None:
        self.events.append(("OUT", book_code))

    def return_book(self, book_code: str) -> None:
        self.events.append(("IN", book_code))

    def active_loan_count(self) -> int:
        # Must walk all n historical events every time!
        outs = sum(1 for action, _ in self.events if action == "OUT")
        ins = sum(1 for action, _ in self.events if action == "IN")
        return outs - ins


class TrackedLoanCard:
    """Tracks currently checked-out books so count is O(1)."""

    def __init__(self, card_id: str) -> None:
        self.card_id = card_id
        self.checked_out: list[str] = []
        self.total_checkouts: int = 0  # O(1) maintained lifetime counter

    def borrow(self, book_code: str) -> None:
        self.checked_out.append(book_code)
        self.total_checkouts += 1

    def return_book(self, book_code: str) -> None:
        self.checked_out.remove(book_code)

    def active_loan_count(self) -> int:
        # Python lists cache their length internally -> O(1)
        return len(self.checked_out)


def main() -> None:
    log_card = EventLogCard("LIB-101")
    fast_card = TrackedLoanCard("LIB-101")
    for code in ("PY-01", "OOP-02", "SQL-03"):
        log_card.borrow(code)
        fast_card.borrow(code)
    log_card.return_book("OOP-02")
    fast_card.return_book("OOP-02")

    print("EventLogCard active:   ", log_card.active_loan_count())
    print("TrackedLoanCard active:", fast_card.active_loan_count())
    print("Lifetime checkouts:    ", fast_card.total_checkouts)


if __name__ == "__main__":
    main()
