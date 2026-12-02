"""Guided Project — Complete Reference: Exact-Arithmetic Money Library.

Implements an immutable, hashable, Decimal-backed `Money` Value Object
integrating cleanly with Python's Data Model:
- `__repr__`, `__str__`, `__bool__`
- `__eq__`, `__hash__` (quantized canonical form preserves hash contract)
- `__lt__` + `@total_ordering` (strict same-currency ordering)
- `__add__`, `__sub__`, `__mul__`, `__rmul__`, `__neg__`
- Always returns `NotImplemented` for unsupported operand types.
"""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import total_ordering

CURRENCY_QUANTUM: dict[str, Decimal] = {
    "USD": Decimal("0.01"),
    "EUR": Decimal("0.01"),
    "JPY": Decimal("1"),
}


@total_ordering
class Money:
    """Immutable exact-arithmetic monetary amount."""

    __slots__ = ("_amount", "_currency")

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

    @classmethod
    def zero(cls, currency: str = "USD") -> Money:
        return cls(0, currency)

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

    def __bool__(self) -> bool:
        return self._amount != 0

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


def sum_money(amounts: Iterable[Money], currency: str = "USD") -> Money:
    """Sum an iterable of Money objects safely starting from Money.zero."""
    total = Money.zero(currency)
    for item in amounts:
        total = total + item
    return total


def render_invoice(
    items: list[tuple[str, Money, int]],
    tax_rate: Decimal,
    currency: str = "USD",
) -> str:
    """Render an exact-arithmetic invoice summary."""
    lines = ["EXACT-ARITHMETIC INVOICE", "-" * 48]
    subtotals: list[Money] = []
    for label, unit_price, qty in items:
        line_total = qty * unit_price
        subtotals.append(line_total)
        lines.append(f"{label:<22} | x{qty:<2} | {str(line_total):>16}")
    subtotal = sum_money(subtotals, currency)
    tax = subtotal * tax_rate
    grand_total = subtotal + tax
    lines.append("-" * 48)
    lines.append(f"{'Subtotal':<28} {str(subtotal):>19}")
    lines.append(f"{'Tax (8.25%)':<28} {str(tax):>19}")
    lines.append(f"{'TOTAL DUE':<28} {str(grand_total):>19}")
    return "\n".join(lines)


def main() -> None:
    invoice_items = [
        ("Espresso Blend 1kg", Money("24.50", "USD"), 2),
        ("Ceramic Dripper", Money("18.95", "USD"), 1),
        ("Paper Filter Pack", Money("4.10", "USD"), 3),
    ]
    print(render_invoice(invoice_items, Decimal("0.0825"), "USD"))


if __name__ == "__main__":
    main()
