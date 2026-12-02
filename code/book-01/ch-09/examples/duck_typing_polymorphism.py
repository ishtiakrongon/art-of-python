"""Chapter 9 Example: Duck typing & dynamic dispatch (zero isinstance)."""

from typing import Any


class CardPayment:
    """No base class needed — simply implements .charge(amount)."""

    def __init__(self, last4: str) -> None:
        self.last4 = last4

    def charge(self, amount: int) -> str:
        return f"Card ****{self.last4}: approved ¥{amount:,}"


class VoucherPayment:
    """Completely unrelated class with the same .charge(amount) shape."""

    def __init__(self, code: str) -> None:
        self.code = code

    def charge(self, amount: int) -> str:
        return f"Voucher {self.code}: redeemed ¥{amount:,}"


class PointsWallet:
    """Added later — zero edits required inside process_all()!"""

    def __init__(self, member_id: str) -> None:
        self.member_id = member_id

    def charge(self, amount: int) -> str:
        return f"Points {self.member_id}: spent ¥{amount:,} equiv"


def process_all(charges: list[tuple[Any, int]]) -> list[str]:
    """Zero isinstance() checks: relies purely on dynamic dispatch."""
    return [method.charge(amount) for method, amount in charges]


def main() -> None:
    batch: list[tuple[Any, int]] = [
        (CardPayment("4242"), 12000),
        (VoucherPayment("STAY-50"), 8000),
        (PointsWallet("M-104"), 3500),
    ]
    for line in process_all(batch):
        print(line)


if __name__ == "__main__":
    main()
