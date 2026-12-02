"""Read-only @property and validated setter gatekeepers."""


class ControlledWallet:
    def __init__(self, balance_yen: int, daily_limit: int = 50_000) -> None:
        self._balance_yen = balance_yen
        self._daily_limit = 0
        self.daily_limit = daily_limit  # Routes through setter!

    @property
    def balance(self) -> int:
        """Read-only view of the current balance (no setter!)."""
        return self._balance_yen

    @property
    def daily_limit(self) -> int:
        return self._daily_limit

    @daily_limit.setter
    def daily_limit(self, new_limit: int) -> None:
        if isinstance(new_limit, bool) or not isinstance(new_limit, int):
            raise TypeError("daily_limit must be an exact whole-yen int.")
        if new_limit <= 0:
            raise ValueError("daily_limit must be positive.")
        self._daily_limit = new_limit


def main() -> None:
    wallet = ControlledWallet(12_000, daily_limit=30_000)
    print(f"balance={wallet.balance}, daily_limit={wallet.daily_limit}")
    wallet.daily_limit = 20_000
    print(f"updated daily_limit={wallet.daily_limit}")

    try:
        wallet.balance = 999_999  # type: ignore[misc]
    except AttributeError as exc:
        print(f"Blocked direct write: {exc}")


if __name__ == "__main__":
    main()
