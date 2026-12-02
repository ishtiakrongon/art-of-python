"""Debugging Lab (Intentional Bugs): mutable dataclass default & frozen write."""

from dataclasses import dataclass


def trigger_mutable_default_bug() -> type:
    @dataclass
    class BrokenCart:
        customer: str
        items: list[str] = []  # BUG: mutable default rejected by @dataclass!

    return BrokenCart


@dataclass(frozen=True, slots=True)
class FrozenPrice:
    amount_yen: int
    currency: str = "JPY"


def trigger_frozen_mutation_bug() -> None:
    price = FrozenPrice(1500)
    price.amount_yen = 1200  # BUG: cannot assign to a frozen dataclass field!
