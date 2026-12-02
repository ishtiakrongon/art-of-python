"""Alternative constructors with @classmethod and typing.Self."""

from typing import ClassVar, Self


class LibraryCard:
    default_quota: ClassVar[int] = 5

    def __init__(
        self,
        card_id: str,
        member_name: str,
        max_books: int | None = None,
    ) -> None:
        self.card_id = card_id.strip()
        self.member_name = member_name.strip()
        self.max_books = (
            self.default_quota if max_books is None else max_books
        )

    @classmethod
    def from_dict(cls, raw: dict[str, str | int]) -> Self:
        card_id = str(raw["card_id"])
        member_name = str(raw["member_name"])
        max_books = int(raw["max_books"]) if "max_books" in raw else None
        return cls(
            card_id=card_id, member_name=member_name, max_books=max_books
        )

    @classmethod
    def from_csv_line(cls, line: str) -> Self:
        parts = [part.strip() for part in line.split(",")]
        if len(parts) not in (2, 3):
            raise ValueError(f"Expected 2 or 3 CSV columns, got {len(parts)}")
        max_books = int(parts[2]) if len(parts) == 3 else None
        return cls(parts[0], parts[1], max_books)


class JuniorLibraryCard(LibraryCard):
    """Subclass with a smaller default borrowing quota."""

    default_quota: ClassVar[int] = 2


def main() -> None:
    adult = LibraryCard.from_dict(
        {"card_id": "LIB-201", "member_name": "Hana Sato"}
    )
    junior = JuniorLibraryCard.from_csv_line("LIB-202, Sora Ito")

    print(
        f"adult:  {type(adult).__name__} | quota={adult.max_books} "
        f"| {adult.member_name}"
    )
    print(
        f"junior: {type(junior).__name__} | quota={junior.max_books} "
        f"| {junior.member_name}"
    )


if __name__ == "__main__":
    main()
