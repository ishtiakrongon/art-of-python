"""Contrasting __repr__ (developer unambiguous) vs. __str__ (user-facing)."""

from decimal import Decimal


class MoneyPreview:
    def __init__(self, amount: str, currency: str = "USD") -> None:
        self._amount = Decimal(amount).quantize(Decimal("0.01"))
        self._currency = currency.upper()

    def __repr__(self) -> str:
        # Unambiguous developer representation (valid constructor call!)
        return f"MoneyPreview('{self._amount}', '{self._currency}')"

    def __str__(self) -> str:
        # Clean user-facing display format
        return f"{self._currency} {self._amount:,.2f}"


if __name__ == "__main__":
    coffee = MoneyPreview("4.50", "USD")
    print("str(): ", str(coffee))
    print("repr():", repr(coffee))
    print("In list:", [coffee])  # Containers always call __repr__!
