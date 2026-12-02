"""Chapter 9 Example: Injecting deterministic stubs/fakes in unit tests."""

from typing import Any


class BookingCheckout:
    """High-level coordinator unaware of whether payment is real or a stub."""

    def __init__(self, payment_method: Any) -> None:
        self._payment = payment_method

    def settle(self, amount_yen: int) -> str:
        ok, message = self._payment.charge(amount_yen)
        status = "PAID" if ok else "FAILED"
        return f"[{status}] ¥{amount_yen:,} ({message})"


class RecordingApprovedFake:
    """Test double: records every call offline and always approves."""

    def __init__(self) -> None:
        self.charged_amounts: list[int] = []

    def charge(self, amount_yen: int) -> tuple[bool, str]:
        self.charged_amounts.append(amount_yen)
        return (True, "fake-ok")


class FailingGatewayStub:
    """Test double: deterministically simulates an upstream decline."""

    def __init__(self, reason: str = "Simulated timeout") -> None:
        self.reason = reason

    def charge(self, amount_yen: int) -> tuple[bool, str]:
        return (False, self.reason)


def main() -> None:
    fake = RecordingApprovedFake()
    print(BookingCheckout(fake).settle(15000))
    print("Recorded charges:", fake.charged_amounts)

    stub = FailingGatewayStub("Bank maintenance window")
    print(BookingCheckout(stub).settle(15000))


if __name__ == "__main__":
    main()
