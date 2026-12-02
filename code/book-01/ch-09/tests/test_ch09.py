"""Pytest verification suite for Book 1, Chapter 9."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH09_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH09_DIR / "project"
EXAMPLES_DIR = CH09_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


m1 = load_module(PROJECT_DIR / "m1_payment_methods.py", "b01_c09_m1")
payments = load_module(PROJECT_DIR / "payments.py", "b01_c09_payments")
ex_smell = load_module(
    EXAMPLES_DIR / "isinstance_chain_smell.py", "b01_c09_ex_smell"
)
ex_duck = load_module(
    EXAMPLES_DIR / "duck_typing_polymorphism.py", "b01_c09_ex_duck"
)
ex_stub = load_module(
    EXAMPLES_DIR / "stub_injection_demo.py", "b01_c09_ex_stub"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "duck_typing_typo_bug.py", "b01_c09_ex_bug"
)


def test_heterogeneous_batch_processing_and_totals() -> None:
    processor = payments.CheckoutProcessor()
    card = payments.CardPayment("4242", credit_limit=25000)
    bank = payments.BankTransferPayment("SMBC-12", balance=15000)
    voucher = payments.HotelVoucherPayment("STAY-1", face_value=10000)
    stub = payments.FailingPaymentStub("Network offline")

    receipts = processor.process_batch(
        [
            (card, 18000),
            (card, 10000),  # exceeds remaining 7000
            (bank, 15000),
            (voucher, 8000),
            (voucher, 2000),  # already redeemed
            (stub, 5000),
        ]
    )

    assert len(receipts) == 6
    assert [r.approved for r in receipts] == [
        True,
        False,
        True,
        True,
        False,
        False,
    ]
    assert processor.approved_total() == 41000
    assert processor.declined_count() == 3
    assert card.remaining_limit == 7000
    assert bank.balance == 0
    assert stub.attempts == 1


def test_custom_unrelated_duck_typed_plugin_works_without_changes() -> None:
    class LocalCashRegister:
        def charge(self, amount_yen: int, ref_id: str):
            return payments.PaymentReceipt(
                ref_id, "FrontDesk Cash", amount_yen, True, "Cash received"
            )

    processor = payments.CheckoutProcessor()
    receipt = processor.process(LocalCashRegister(), 6500)
    assert receipt.approved is True
    assert receipt.method_name == "FrontDesk Cash"
    assert processor.approved_total() == 6500


def test_validation_guards() -> None:
    processor = payments.CheckoutProcessor()
    card = payments.CardPayment("1234", 10000)
    with pytest.raises(ValueError, match="positive"):
        processor.process(card, 0)
    with pytest.raises(ValueError, match="4 digits"):
        payments.CardPayment("42", 10000)
    with pytest.raises(ValueError):
        payments.BankTransferPayment(" ", 5000)
    with pytest.raises(ValueError):
        payments.HotelVoucherPayment("V-1", 0)


def test_summary_report_contains_counts_and_totals() -> None:
    processor = payments.CheckoutProcessor()
    processor.process(payments.CardPayment("9999", 20000), 12000)
    processor.process(payments.FailingPaymentStub("Declined"), 4000)
    summary = processor.render_summary()
    assert "HOTEL CHECKOUT SETTLEMENT REPORT" in summary
    assert "Approved: 1 (¥12,000) | Declined: 1" in summary


def test_m1_and_examples() -> None:
    c1 = m1.CardPayment("4242", 15000)
    assert c1.charge(10000, "PAY-001").approved is True
    assert c1.charge(6000, "PAY-002").approved is False

    assert "4242" in ex_smell.charge_brittle(
        ex_smell.CardPayment("4242"), 500
    )

    out = ex_duck.process_all(
        [
            (ex_duck.CardPayment("1111"), 2000),
            (ex_duck.PointsWallet("M-1"), 1000),
        ]
    )
    assert len(out) == 2

    fake = ex_stub.RecordingApprovedFake()
    assert "[PAID]" in ex_stub.BookingCheckout(fake).settle(9000)
    assert fake.charged_amounts == [9000]
    assert "[FAILED]" in ex_stub.BookingCheckout(
        ex_stub.FailingGatewayStub("Down")
    ).settle(9000)


def test_debugging_lab_duck_typing_typo_raises_attribute_error() -> None:
    with pytest.raises(AttributeError, match="charge"):
        ex_bug.trigger_bug()
