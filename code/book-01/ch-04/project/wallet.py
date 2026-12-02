"""Guided Project — Complete Reference: Whole-Yen Digital Wallet.

Demonstrates strict domain invariants, read-only @property accessors,
controlled setters, custom domain exceptions, exact int (non-bool) runtime
validation, validate-before-mutate safety, and an immutable ledger snapshot.
"""

from __future__ import annotations


class InsufficientFundsError(ValueError):
    """Raised when a withdrawal or transfer exceeds the wallet balance."""


def require_whole_yen(
    value: object,
    *,
    field: str,
    allow_zero: bool = False,
) -> int:
    """Validate that `value` is an exact whole-yen int (rejecting bool)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(
            f"{field} must be a whole-yen int, got {type(value).__name__}."
        )
    if allow_zero:
        if value < 0:
            raise ValueError(f"{field} must be non-negative.")
    elif value <= 0:
        raise ValueError(f"{field} must be positive.")
    return value


class YenWallet:
    def __init__(
        self,
        owner: str,
        opening_balance: int = 0,
        daily_limit: int = 50_000,
    ) -> None:
        if not owner.strip():
            raise ValueError("Owner name must not be empty.")
        clean_opening = require_whole_yen(
            opening_balance, field="opening_balance", allow_zero=True
        )
        clean_limit = require_whole_yen(daily_limit, field="daily_limit")

        self._owner = owner.strip()
        self._balance_yen = clean_opening
        self._daily_limit = clean_limit
        self._transactions: list[str] = []
        if clean_opening > 0:
            self._transactions.append(f"OPEN     +¥{clean_opening:,}")

    @property
    def owner(self) -> str:
        return self._owner

    @property
    def balance(self) -> int:
        return self._balance_yen

    @property
    def daily_limit(self) -> int:
        return self._daily_limit

    @daily_limit.setter
    def daily_limit(self, new_limit: int) -> None:
        self._daily_limit = require_whole_yen(new_limit, field="daily_limit")

    @property
    def transactions(self) -> tuple[str, ...]:
        """Return an immutable snapshot of transaction history."""
        return tuple(self._transactions)

    def deposit(self, amount: int) -> None:
        clean = require_whole_yen(amount, field="deposit amount")
        self._balance_yen += clean
        self._transactions.append(f"DEPOSIT  +¥{clean:,}")

    def withdraw(self, amount: int) -> None:
        clean = require_whole_yen(amount, field="withdrawal amount")
        if clean > self._daily_limit:
            raise ValueError(
                f"Withdrawal ¥{clean:,} exceeds daily limit "
                f"¥{self._daily_limit:,}."
            )
        if clean > self._balance_yen:
            raise InsufficientFundsError(
                f"Cannot withdraw ¥{clean:,} with balance "
                f"¥{self._balance_yen:,}."
            )
        self._balance_yen -= clean
        self._transactions.append(f"WITHDRAW -¥{clean:,}")

    def transfer_to(self, recipient: YenWallet, amount: int) -> None:
        if recipient is self:
            raise ValueError("Cannot transfer to the same wallet.")
        clean = require_whole_yen(amount, field="transfer amount")
        if clean > self._daily_limit:
            raise ValueError(
                f"Transfer ¥{clean:,} exceeds daily limit "
                f"¥{self._daily_limit:,}."
            )
        if clean > self._balance_yen:
            raise InsufficientFundsError(
                f"Cannot transfer ¥{clean:,} with balance "
                f"¥{self._balance_yen:,}."
            )

        # Validate-before-mutate: every check passed before touching state.
        self._balance_yen -= clean
        recipient._balance_yen += clean
        self._transactions.append(
            f"SENT     -¥{clean:,} -> {recipient.owner}"
        )
        recipient._transactions.append(
            f"RECEIVED +¥{clean:,} <- {self.owner}"
        )

    def format_statement(self) -> str:
        divider = "-" * 44
        lines = [
            f"WALLET STATEMENT: {self._owner}",
            divider,
        ]
        if self._transactions:
            lines.extend(self._transactions)
        else:
            lines.append("(no transactions)")
        lines.append(divider)
        lines.append(
            f"BALANCE: ¥{self._balance_yen:,} "
            f"(Daily Limit: ¥{self._daily_limit:,})"
        )
        return "\n".join(lines)


def main() -> None:
    hana = YenWallet("Hana Sato", opening_balance=10_000, daily_limit=20_000)
    kenji = YenWallet("Kenji Mori", opening_balance=2_000)

    hana.deposit(5_000)
    hana.withdraw(2_500)
    hana.transfer_to(kenji, 4_000)

    print(hana.format_statement())
    print()
    print(kenji.format_statement())


if __name__ == "__main__":
    main()
