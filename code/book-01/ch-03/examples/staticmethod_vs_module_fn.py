"""Compare a plain module-level helper function vs. @staticmethod."""


# Usually cleaner in Python: a plain module-level function.
def normalize_book_code(raw_code: str) -> str:
    cleaned = raw_code.strip().upper().replace(" ", "-")
    if not cleaned:
        raise ValueError("Book code must not be empty.")
    return cleaned


class LibraryPolicy:
    """When @staticmethod makes sense: an overridable rule hook on a class."""

    @staticmethod
    def is_valid_card_id(card_id: str) -> bool:
        return card_id.startswith("LIB-") and len(card_id) == 7


class ResearchLibraryPolicy(LibraryPolicy):
    @staticmethod
    def is_valid_card_id(card_id: str) -> bool:
        return card_id.startswith("RES-") and len(card_id) == 7


def main() -> None:
    print("Normalized code:", normalize_book_code("  py 101  "))
    print("Standard valid? ", LibraryPolicy.is_valid_card_id("LIB-101"))
    print(
        "Research valid? ", ResearchLibraryPolicy.is_valid_card_id("RES-901")
    )


if __name__ == "__main__":
    main()
