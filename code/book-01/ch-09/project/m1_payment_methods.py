"""Guided Project — Milestone 1: Duck-typed payment methods & receipts."""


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


class HotelVoucherPayment:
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


def main() -> None:
    card = CardPayment("4242", credit_limit=25000)
    voucher = HotelVoucherPayment("VIP-01", face_value=10000)
    print(card.charge(14000, "PAY-001").format_line())
    print(voucher.charge(10000, "PAY-002").format_line())
    print(voucher.charge(5000, "PAY-003").format_line())


if __name__ == "__main__":
    main()
