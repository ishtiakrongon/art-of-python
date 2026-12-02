"""Comparing boilerplate-heavy manual classes against @dataclass."""

from dataclasses import dataclass


class PriceManual:
    def __init__(self, amount_yen: int, currency: str = "JPY") -> None:
        self.amount_yen = amount_yen
        self.currency = currency

    def __repr__(self) -> str:
        return (
            f"PriceManual(amount_yen={self.amount_yen!r}, "
            f"currency={self.currency!r})"
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PriceManual):
            return NotImplemented
        return (
            self.amount_yen == other.amount_yen
            and self.currency == other.currency
        )


@dataclass(frozen=True, slots=True)
class Price:
    amount_yen: int
    currency: str = "JPY"


if __name__ == "__main__":
    p1 = Price(1800)
    p2 = Price(1800, "JPY")
    print(p1)
    print("Equal by value?", p1 == p2)
    print("Same object?", p1 is p2)
