"""Contrasting Python @decorator syntax with GoF Object Decorators."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Protocol


# --- 1. Python @decorator (wraps a function at definition time) ---
def trace_calls[**P, R](fn: Callable[P, R]) -> Callable[P, R]:
    @wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        result = fn(*args, **kwargs)
        return result

    return wrapper


@trace_calls
def quote_room(nights: int, rate: int) -> int:
    """Compute whole-yen subtotal for a stay."""
    return nights * rate


# --- 2. GoF Object Decorator (stacks runtime objects sharing a Protocol) ---
class PricingService(Protocol):
    def price(self, room_code: str) -> int: ...


class BaseRoomPricing:
    def __init__(self, rates: dict[str, int]) -> None:
        self._rates = rates

    def price(self, room_code: str) -> int:
        return self._rates[room_code]


class MemberDiscountDecorator:
    def __init__(self, wrapped: PricingService, percent_off: int) -> None:
        self._wrapped = wrapped
        self._percent_off = percent_off

    def price(self, room_code: str) -> int:
        base = self._wrapped.price(room_code)
        return base - (base * self._percent_off) // 100


class ConsumptionTaxDecorator:
    def __init__(self, wrapped: PricingService, tax_percent: int) -> None:
        self._wrapped = wrapped
        self._tax_percent = tax_percent

    def price(self, room_code: str) -> int:
        subtotal = self._wrapped.price(room_code)
        return subtotal + (subtotal * self._tax_percent) // 100


def main() -> None:
    print(f"Function metadata preserved: {quote_room.__name__}")
    base = BaseRoomPricing({"DELUXE": 20_000})
    stacked: PricingService = ConsumptionTaxDecorator(
        MemberDiscountDecorator(base, percent_off=10),
        tax_percent=10,
    )
    print(f"Base: ¥{base.price('DELUXE'):,}")
    print(f"Discounted + Taxed: ¥{stacked.price('DELUXE'):,}")


if __name__ == "__main__":
    main()
