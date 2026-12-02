"""Guided Project — Milestone 1: Safe Decimal-Backed Money Construction."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CURRENCY_QUANTUM: dict[str, Decimal] = {
    "USD": Decimal("0.01"),
    "EUR": Decimal("0.01"),
    "JPY": Decimal("1"),
}


class Money:
    """Immutable exact-arithmetic monetary amount."""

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


def main() -> None:
    usd = Money("19.95", "usd")
    jpy = Money(1800, "JPY")
    print(repr(usd), "->", str(usd))
    print(repr(jpy), "->", str(jpy))


if __name__ == "__main__":
    main()
