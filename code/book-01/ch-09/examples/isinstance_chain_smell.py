"""Chapter 9 Example: The brittle if/elif isinstance(...) hub anti-pattern."""


class CardPayment:
    def __init__(self, last4: str) -> None:
        self.last4 = last4


class VoucherPayment:
    def __init__(self, code: str) -> None:
        self.code = code


def charge_brittle(method: CardPayment | VoucherPayment, amount: int) -> str:
    """Anti-pattern: every new payment type forces editing this function."""
    if isinstance(method, CardPayment):
        return f"Charged ¥{amount:,} to card ****{method.last4}"
    elif isinstance(method, VoucherPayment):
        return f"Redeemed ¥{amount:,} from voucher {method.code}"
    else:
        raise TypeError(f"Unsupported payment type: {type(method).__name__}")


def main() -> None:
    print(charge_brittle(CardPayment("4242"), 12000))
    print(charge_brittle(VoucherPayment("STAY-50"), 8000))


if __name__ == "__main__":
    main()
