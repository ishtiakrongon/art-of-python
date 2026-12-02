"""Debugging Lab: Two classic @classmethod bugs (missing cls & hardcoded class)."""


class MissingClsCard:
    def __init__(self, card_id: str, member_name: str) -> None:
        self.card_id = card_id
        self.member_name = member_name

    # BUG 1: Forgot the `cls` parameter! Python still passes the class
    # automatically as the first argument, crashing with TypeError.
    @classmethod
    def from_csv_line(line: str) -> "MissingClsCard":
        card_id, member_name = [p.strip() for p in line.split(",")]
        return MissingClsCard(card_id, member_name)


class HardcodedBaseCard:
    default_quota = 5

    def __init__(self, card_id: str, member_name: str) -> None:
        self.card_id = card_id
        self.member_name = member_name
        self.max_books = self.default_quota

    # BUG 2: Hardcodes `HardcodedBaseCard(...)` instead of `cls(...)`!
    # Subclasses calling `JuniorCard.from_csv_line(...)` silently get the
    # wrong type back.
    @classmethod
    def from_csv_line(cls, line: str) -> "HardcodedBaseCard":
        card_id, member_name = [p.strip() for p in line.split(",")]
        return HardcodedBaseCard(card_id, member_name)


class JuniorCard(HardcodedBaseCard):
    default_quota = 2


def trigger_missing_cls_bug() -> MissingClsCard:
    return MissingClsCard.from_csv_line("LIB-101, Hana Sato")


def trigger_hardcoded_class_bug() -> None:
    card = JuniorCard.from_csv_line("LIB-202, Sora Ito")
    assert isinstance(card, JuniorCard), (
        f"Expected JuniorCard, got {type(card).__name__} "
        f"(quota={card.max_books})"
    )


if __name__ == "__main__":
    trigger_hardcoded_class_bug()
