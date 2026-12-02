"""Guided Project — Milestone 2: Equality, Hashing & Ordering Contracts."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import total_ordering

CURRENCY_QUANTUM: dict[str, Decimal] = {
    "USD": Decimal("0.01"),
    "EUR": Decimal("0.01"),
    "JPY": Decimal("1"),
}


@total_ordering
class Money:
    def __init__(
        self,
        amount: str | int | Decimal,
        currency: str = "USD",
    ) -> None:
        if isinstance(amount, (float, bool)):
            raise TypeError(
                "Construct Money from str, int, or Decimal — never float."
            )
        code = currency.strip().upper()
        if code not in CURRENCY_QUANTUM:
            raise ValueError(f"Unsupported currency: {currency!r}")
        try:
            raw = Decimal(amount)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid monetary amount: {amount!r}") from exc
        if not raw.is_finite():
            raise ValueError("Monetary amount must be finite.")

        self._amount = raw.quantize(
            CURRENCY_QUANTUM[code], rounding=ROUND_HALF_UP
        )
        self._currency = code

    @property
    def amount(self) -> Decimal:
        return self._amount

    @property
    def currency(self) -> str:
        return self._currency

    def __repr__(self) -> str:
        return f"Money('{self._amount}', '{self._currency}')"

    def __str__(self) -> str:
        if self._currency == "JPY":
            return f"¥{self._amount:,.0f}"
        return f"{self._currency} {self._amount:,.2f}"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return (
            self._currency == other._currency
            and self._amount == other._amount
        )

    def __hash__(self) -> int:
        # Both _amount (quantized) and _currency are immutable -> safe hash!
        return hash((self._currency, self._amount))

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        if self._currency != other._currency:
            raise ValueError(
                f"Cannot compare {self._currency} with {other._currency}."
            )
        return self._amount < other._amount


def main() -> None:
    a = Money("10", "USD")
    b = Money("10.00", "USD")
    c = Money("12.50", "USD")
    print("Equal?", a == b, "| Same hash?", hash(a) == hash(b))
    print("Sorted:", sorted([c, a]))


if __name__ == "__main__":
    main()
