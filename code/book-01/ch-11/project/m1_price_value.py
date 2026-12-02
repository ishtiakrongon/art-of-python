"""Guided Project — Milestone 1: Validated, Frozen Price Value Object."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Price:
    amount_yen: int
    currency: str = "JPY"

    def __post_init__(self) -> None:
        if self.amount_yen < 0:
            raise ValueError("amount_yen must be non-negative.")
        cleaned = self.currency.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("currency must be a 3-letter ISO code.")
        object.__setattr__(self, "currency", cleaned)

    def scale(self, quantity: int) -> Price:
        if quantity < 0:
            raise ValueError("quantity must be non-negative.")
        return Price(self.amount_yen * quantity, self.currency)

    def format_yen(self) -> str:
        return f"¥{self.amount_yen:,}"


def main() -> None:
    unit = Price(1800, " jpy ")
    three = unit.scale(3)
    print("Unit:", unit, "->", unit.format_yen())
    print("3 units:", three, "->", three.format_yen())
    print("Value equality:", Price(5400) == three)


if __name__ == "__main__":
    main()
