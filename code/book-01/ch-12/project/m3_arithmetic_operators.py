"""Guided Project — Milestone 3: Exact Arithmetic & Reflected Operators."""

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

    def _check_currency(self, other: Money) -> None:
        if self._currency != other._currency:
            raise ValueError(
                f"Currency mismatch: {self._currency} vs {other._currency}."
            )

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
        return hash((self._currency, self._amount))

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        self._check_currency(other)
        return self._amount < other._amount

    def __add__(self, other: object) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._check_currency(other)
        return Money(self._amount + other._amount, self._currency)

    def __sub__(self, other: object) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._check_currency(other)
        return Money(self._amount - other._amount, self._currency)

    def __mul__(self, factor: object) -> Money:
        if isinstance(factor, bool) or not isinstance(factor, (int, Decimal)):
            return NotImplemented
        return Money(self._amount * factor, self._currency)

    def __rmul__(self, factor: object) -> Money:
        return self.__mul__(factor)

    def __neg__(self) -> Money:
        return Money(-self._amount, self._currency)


def main() -> None:
    dime = Money("0.10", "USD")
    twenty = Money("0.20", "USD")
    exact_sum = dime + twenty
    print(f"{dime} + {twenty} = {exact_sum}")
    print(f"3 * {exact_sum} = {3 * exact_sum}")


if __name__ == "__main__":
    main()
