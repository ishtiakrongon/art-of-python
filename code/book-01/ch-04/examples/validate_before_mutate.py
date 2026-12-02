"""Contrast corrupt mutate-first logic vs. atomic validate-before-mutate."""

import contextlib


class BrokenTransferAccount:
    """Mutates BEFORE validating all preconditions — leaves corrupt state!"""

    def __init__(self, balance: int) -> None:
        self.balance = balance
        self.withdrawals: list[int] = []

    def withdraw_with_fee(self, amount: int, fee: int) -> None:
        # BUG: subtracts amount first, then checks if fee can be covered!
        self.balance -= amount
        if self.balance < fee:
            raise ValueError("Insufficient funds for withdrawal fee.")
        self.balance -= fee
        self.withdrawals.append(amount)


class AtomicAccount:
    """Validates EVERY rule before changing a single attribute."""

    def __init__(self, balance: int) -> None:
        self._balance = balance
        self._withdrawals: list[int] = []

    @property
    def balance(self) -> int:
        return self._balance

    def withdraw_with_fee(self, amount: int, fee: int) -> None:
        if amount <= 0 or fee < 0:
            raise ValueError("Amount must be positive and fee non-negative.")
        total_debit = amount + fee
        if total_debit > self._balance:
            raise ValueError("Insufficient funds for withdrawal and fee.")

        # All checks passed -> now mutate cleanly!
        self._balance -= total_debit
        self._withdrawals.append(amount)


def main() -> None:
    broken = BrokenTransferAccount(1_000)
    with contextlib.suppress(ValueError):
        broken.withdraw_with_fee(amount=950, fee=100)
    print(f"Broken account balance after failed call: ¥{broken.balance:,}")

    safe = AtomicAccount(1_000)
    with contextlib.suppress(ValueError):
        safe.withdraw_with_fee(amount=950, fee=100)
    print(f"Atomic account balance after failed call: ¥{safe.balance:,}")


if __name__ == "__main__":
    main()
