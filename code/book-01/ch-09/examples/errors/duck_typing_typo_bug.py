"""Chapter 9 Debugging Lab: Duck-typing AttributeError on misspelled method.

Intentional bug: GiftCardPayment defines `pay()` instead of `charge()`.
Because pure duck typing has no static contract check, Python accepts the
class and only crashes at runtime inside `run_checkout()`!
(In Chapter 10, typing.Protocol catches this bug statically via Pyright.)
"""

from typing import Any


class GiftCardPayment:
    def __init__(self, code: str) -> None:
        self.code = code

    # BUG: Caller expects .charge(amount), but author wrote .pay(amount)!
    def pay(self, amount: int) -> str:
        return f"GiftCard {self.code}: ¥{amount:,}"


def run_checkout(payment_method: Any, amount: int) -> str:
    return payment_method.charge(amount)


def trigger_bug() -> str:
    gift_card = GiftCardPayment("GC-900")
    return run_checkout(gift_card, 5000)


if __name__ == "__main__":
    trigger_bug()
