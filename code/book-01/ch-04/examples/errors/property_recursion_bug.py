"""Debugging Lab: Infinite RecursionError inside @property getter/setter."""


class RecursiveGetterWallet:
    def __init__(self, balance: int) -> None:
        self._balance = balance

    @property
    def balance(self) -> int:
        # BUG: Reading `self.balance` calls this exact property again forever!
        return self.balance


class RecursiveSetterWallet:
    def __init__(self, limit: int) -> None:
        self._daily_limit = limit

    @property
    def daily_limit(self) -> int:
        return self._daily_limit

    @daily_limit.setter
    def daily_limit(self, value: int) -> None:
        # BUG: Writing `self.daily_limit = value` calls this setter forever!
        self.daily_limit = value


def trigger_getter_recursion() -> int:
    wallet = RecursiveGetterWallet(5_000)
    return wallet.balance


def trigger_setter_recursion() -> None:
    wallet = RecursiveSetterWallet(10_000)
    wallet.daily_limit = 20_000


if __name__ == "__main__":
    trigger_getter_recursion()
