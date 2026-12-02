"""Guided Project — Milestone 1: Read-only balance property & basic guards."""


class YenWallet:
    def __init__(self, owner: str, opening_balance: int = 0) -> None:
        if not owner.strip():
            raise ValueError("Owner name must not be empty.")
        if opening_balance < 0:
            raise ValueError("Opening balance cannot be negative.")
        self._owner = owner.strip()
        self._balance_yen = opening_balance

    @property
    def owner(self) -> str:
        return self._owner

    @property
    def balance(self) -> int:
        return self._balance_yen

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        self._balance_yen += amount

    def withdraw(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        if amount > self._balance_yen:
            raise ValueError("Insufficient funds.")
        self._balance_yen -= amount


def main() -> None:
    wallet = YenWallet("Hana Sato", opening_balance=5_000)
    wallet.deposit(3_000)
    wallet.withdraw(1_500)
    print(f"{wallet.owner}: ¥{wallet.balance:,}")


if __name__ == "__main__":
    main()
