"""Guided Project — Complete Reference: Multi-Method Payment Simulator.

Demonstrates pure duck-typed polymorphism:
- CardPayment, BankTransferPayment, HotelVoucherPayment, and
  FailingPaymentStub share NO base class — only the `.charge(amount, ref)`
  behavioral seam.
- CheckoutProcessor processes heterogeneous batches in O(n) linear time
  with ZERO isinstance() checks.
"""

from __future__ import annotations

from typing import Any


class PaymentReceipt:
    def __init__(
        self,
        reference_id: str,
        method_name: str,
        amount_yen: int,
        approved: bool,
        reason: str,
    ) -> None:
        self.reference_id = reference_id
        self.method_name = method_name
        self.amount_yen = amount_yen
        self.approved = approved
        self.reason = reason

    def format_line(self) -> str:
        status = "APPROVED" if self.approved else "DECLINED"
        return (
            f"{self.reference_id} | {self.method_name:<18} | "
            f"¥{self.amount_yen:>7,} | {status:<8} | {self.reason}"
        )


class CardPayment:
    """Offline card simulator tracking remaining credit limit."""

    def __init__(self, card_last4: str, credit_limit: int) -> None:
        if len(card_last4) != 4 or not card_last4.isdigit():
            raise ValueError("card_last4 must be exactly 4 digits.")
        if credit_limit < 0:
            raise ValueError("credit_limit must be non-negative.")
        self.card_last4 = card_last4
        self.remaining_limit = credit_limit

    def charge(self, amount_yen: int, ref_id: str) -> PaymentReceipt:
        label = f"Card ****{self.card_last4}"
        if amount_yen > self.remaining_limit:
            return PaymentReceipt(
                ref_id, label, amount_yen, False, "Exceeds card limit"
            )
        self.remaining_limit -= amount_yen
        return PaymentReceipt(ref_id, label, amount_yen, True, "Authorized")


class BankTransferPayment:
    """Offline bank-account transfer simulator."""

    def __init__(self, account_code: str, balance: int) -> None:
        if not account_code.strip():
            raise ValueError("account_code must not be empty.")
        if balance < 0:
            raise ValueError("balance must be non-negative.")
        self.account_code = account_code.strip()
        self.balance = balance

    def charge(self, amount_yen: int, ref_id: str) -> PaymentReceipt:
        label = f"Bank {self.account_code}"
        if amount_yen > self.balance:
            return PaymentReceipt(
                ref_id, label, amount_yen, False, "Insufficient funds"
            )
        self.balance -= amount_yen
        return PaymentReceipt(ref_id, label, amount_yen, True, "Settled")


class HotelVoucherPayment:
    """Single-use hotel voucher simulator."""

    def __init__(self, voucher_code: str, face_value: int) -> None:
        if not voucher_code.strip():
            raise ValueError("voucher_code must not be empty.")
        if face_value <= 0:
            raise ValueError("face_value must be positive.")
        self.voucher_code = voucher_code.strip()
        self.face_value = face_value
        self.redeemed = False

    def charge(self, amount_yen: int, ref_id: str) -> PaymentReceipt:
        label = f"Voucher {self.voucher_code}"
        if self.redeemed:
            return PaymentReceipt(
                ref_id, label, amount_yen, False, "Voucher already redeemed"
            )
        if amount_yen > self.face_value:
            return PaymentReceipt(
                ref_id, label, amount_yen, False, "Exceeds voucher value"
            )
        self.redeemed = True
        return PaymentReceipt(ref_id, label, amount_yen, True, "Redeemed")


class FailingPaymentStub:
    """Deterministic test double that always declines without network I/O."""

    def __init__(self, reason: str = "Simulated gateway timeout") -> None:
        self.reason = reason
        self.attempts = 0

    def charge(self, amount_yen: int, ref_id: str) -> PaymentReceipt:
        self.attempts += 1
        return PaymentReceipt(
            ref_id, "StubGateway", amount_yen, False, self.reason
        )


class CheckoutProcessor:
    """Processes any duck-typed payment method with zero isinstance checks."""

    def __init__(self) -> None:
        self._receipts: list[PaymentReceipt] = []
        self._next_seq = 1

    def process(self, method: Any, amount_yen: int) -> PaymentReceipt:
        if amount_yen <= 0:
            raise ValueError("amount_yen must be positive.")
        ref_id = f"PAY-{self._next_seq:03d}"
        self._next_seq += 1
        receipt: PaymentReceipt = method.charge(amount_yen, ref_id)
        self._receipts.append(receipt)
        return receipt

    def process_batch(
        self, orders: list[tuple[Any, int]]
    ) -> list[PaymentReceipt]:
        return [self.process(method, amount) for method, amount in orders]

    def approved_total(self) -> int:
        return sum(r.amount_yen for r in self._receipts if r.approved)

    def declined_count(self) -> int:
        return sum(1 for r in self._receipts if not r.approved)

    def receipts(self) -> tuple[PaymentReceipt, ...]:
        return tuple(self._receipts)

    def render_summary(self) -> str:
        rule = "-" * 74
        lines = ["HOTEL CHECKOUT SETTLEMENT REPORT", rule]
        for receipt in self._receipts:
            lines.append(receipt.format_line())
        lines.append(rule)
        approved = len(self._receipts) - self.declined_count()
        lines.append(
            f"Approved: {approved} (¥{self.approved_total():,}) | "
            f"Declined: {self.declined_count()}"
        )
        return "\n".join(lines)


def main() -> None:
    processor = CheckoutProcessor()
    card = CardPayment("4242", credit_limit=30000)
    bank = BankTransferPayment("MUFG-88", balance=20000)
    voucher = HotelVoucherPayment("VIP-01", face_value=10000)
    stub = FailingPaymentStub("Gateway maintenance")

    orders: list[tuple[Any, int]] = [
        (card, 18000),
        (bank, 12000),
        (voucher, 10000),
        (voucher, 5000),
        (stub, 9500),
    ]
    processor.process_batch(orders)
    print(processor.render_summary())


if __name__ == "__main__":
    main()
