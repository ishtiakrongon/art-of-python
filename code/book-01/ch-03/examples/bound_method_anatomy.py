"""Inspect a bound method object's __self__ and __func__ attributes."""


class LibraryCard:
    def __init__(self, card_id: str, member_name: str) -> None:
        self.card_id = card_id
        self.member_name = member_name
        self.borrowed: list[str] = []

    def borrow(self, book_code: str) -> None:
        self.borrowed.append(book_code)


def main() -> None:
    card = LibraryCard("LIB-101", "Hana Sato")

    # Accessing `card.borrow` without () builds a bound method wrapper!
    bound_borrow = card.borrow

    print("type(LibraryCard.borrow):", type(LibraryCard.borrow).__name__)
    print("type(card.borrow):       ", type(bound_borrow).__name__)
    print("__self__ is card?        ", bound_borrow.__self__ is card)
    print(
        "__func__ is class func?  ",
        bound_borrow.__func__ is LibraryCard.borrow,
    )

    # Both calls execute the exact same underlying function with `card`:
    bound_borrow("PY-001")
    LibraryCard.borrow(card, "OOP-002")
    print("Borrowed books:          ", card.borrowed)


if __name__ == "__main__":
    main()
