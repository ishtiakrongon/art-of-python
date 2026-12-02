"""Guided Project — Milestone 2: Custom errors, bool guard & transfer."""


class InsufficientFundsError(ValueError):
    """Raised when a debit exceeds available whole-yen balance."""


def require_whole_yen(
    value: object,
    *,
    field: str,
    allow_zero: bool = False,
) -> int:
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
    def __init__(self, owner: str, opening_balance: int = 0) -> None:
        if not owner.strip():
            raise ValueError("Owner name must not be empty.")
        clean_opening = require_whole_yen(
            opening_balance, field="opening_balance", allow_zero=True
        )
        self._owner = owner.strip()
        self._balance_yen = clean_opening

    @property
    def owner(self) -> str:
        return self._owner

    @property
    def balance(self) -> int:
        return self._balance_yen

    def deposit(self, amount: int) -> None:
        clean = require_whole_yen(amount, field="deposit amount")
        self._balance_yen += clean

    def withdraw(self, amount: int) -> None:
        clean = require_whole_yen(amount, field="withdrawal amount")
        if clean > self._balance_yen:
            raise InsufficientFundsError(
                f"Cannot withdraw ¥{clean:,} "
                f"with balance ¥{self._balance_yen:,}."
            )
        self._balance_yen -= clean

    def transfer_to(self, recipient: YenWallet, amount: int) -> None:
        if recipient is self:
            raise ValueError("Cannot transfer to the same wallet.")
        clean = require_whole_yen(amount, field="transfer amount")
        if clean > self._balance_yen:
            raise InsufficientFundsError(
                f"Cannot transfer ¥{clean:,} "
                f"with balance ¥{self._balance_yen:,}."
            )
        self._balance_yen -= clean
        recipient._balance_yen += clean


def main() -> None:
    hana = YenWallet("Hana Sato", 10_000)
    kenji = YenWallet("Kenji Mori", 2_000)
    hana.transfer_to(kenji, 3_500)
    print(f"Hana: ¥{hana.balance:,} | Kenji: ¥{kenji.balance:,}")


if __name__ == "__main__":
    main()
