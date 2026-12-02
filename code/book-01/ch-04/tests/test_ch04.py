"""Pytest verification suite for Book 1, Chapter 4 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH04_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH04_DIR / "project"
EXAMPLES_DIR = CH04_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


wallet_mod = load_module(PROJECT_DIR / "wallet.py", "b01_c04_wallet")
m1 = load_module(PROJECT_DIR / "m1_wallet_readonly.py", "b01_c04_m1")
m2 = load_module(PROJECT_DIR / "m2_atomic_guards.py", "b01_c04_m2")
ex_mangle = load_module(
    EXAMPLES_DIR / "non_public_and_mangling.py", "b01_c04_ex_mangle"
)
ex_prop = load_module(
    EXAMPLES_DIR / "property_gatekeeper.py", "b01_c04_ex_prop"
)
ex_vbm = load_module(
    EXAMPLES_DIR / "validate_before_mutate.py", "b01_c04_ex_vbm"
)
ex_bool = load_module(EXAMPLES_DIR / "bool_is_int_trap.py", "b01_c04_ex_bool")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "property_recursion_bug.py", "b01_c04_ex_bug"
)


def test_wallet_deposit_withdraw_and_transfer() -> None:
    hana = wallet_mod.YenWallet("Hana Sato", opening_balance=10_000)
    kenji = wallet_mod.YenWallet("Kenji Mori", opening_balance=2_000)

    hana.deposit(5_000)
    hana.withdraw(2_500)
    hana.transfer_to(kenji, 4_000)

    assert hana.balance == 8_500
    assert kenji.balance == 6_000
    assert isinstance(hana.transactions, tuple)
    assert len(hana.transactions) == 4
    assert "BALANCE: ¥8,500" in hana.format_statement()


def test_balance_and_owner_are_read_only_properties() -> None:
    hana = wallet_mod.YenWallet("Hana Sato", 5_000)
    with pytest.raises(AttributeError):
        hana.balance = 999_999
    with pytest.raises(AttributeError):
        hana.owner = "Someone Else"


def test_daily_limit_setter_validates_inputs() -> None:
    hana = wallet_mod.YenWallet("Hana Sato", 10_000, daily_limit=5_000)
    with pytest.raises(ValueError, match="daily limit"):
        hana.withdraw(6_000)
    assert hana.balance == 10_000

    hana.daily_limit = 10_000
    assert hana.daily_limit == 10_000

    with pytest.raises(ValueError):
        hana.daily_limit = 0
    with pytest.raises(TypeError):
        hana.daily_limit = True


def test_failed_operations_leave_state_unchanged_atomically() -> None:
    hana = wallet_mod.YenWallet("Hana Sato", 3_000)
    kenji = wallet_mod.YenWallet("Kenji Mori", 1_000)

    with pytest.raises(wallet_mod.InsufficientFundsError):
        hana.withdraw(5_000)
    assert hana.balance == 3_000
    assert len(hana.transactions) == 1

    with pytest.raises(wallet_mod.InsufficientFundsError):
        hana.transfer_to(kenji, 4_000)
    assert hana.balance == 3_000
    assert kenji.balance == 1_000
    assert len(kenji.transactions) == 1

    with pytest.raises(ValueError, match="same wallet"):
        hana.transfer_to(hana, 500)


@pytest.mark.parametrize("bad_value", [True, False, 12.5, "500", None])
def test_bool_and_non_int_rejected_at_runtime(bad_value: object) -> None:
    hana = wallet_mod.YenWallet("Hana Sato", 5_000)
    with pytest.raises(TypeError):
        hana.deposit(bad_value)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        hana.withdraw(bad_value)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        wallet_mod.YenWallet("Bad", opening_balance=bad_value)  # type: ignore[arg-type]
    assert hana.balance == 5_000


@pytest.mark.parametrize("bad_amount", [0, -1, -500])
def test_non_positive_amounts_rejected(bad_amount: int) -> None:
    hana = wallet_mod.YenWallet("Hana Sato", 5_000)
    with pytest.raises(ValueError):
        hana.deposit(bad_amount)
    with pytest.raises(ValueError):
        hana.withdraw(bad_amount)


def test_examples_and_milestones() -> None:
    box = ex_mangle.WalletBox(10_000, "4821")
    assert hasattr(box, "_WalletBox__pin_code")
    assert not hasattr(box, "__pin_code")

    cw = ex_prop.ControlledWallet(5_000, 10_000)
    assert cw.balance == 5_000

    broken = ex_vbm.BrokenTransferAccount(1_000)
    with pytest.raises(ValueError):
        broken.withdraw_with_fee(950, 100)
    assert broken.balance == 50  # Corrupted!

    safe = ex_vbm.AtomicAccount(1_000)
    with pytest.raises(ValueError):
        safe.withdraw_with_fee(950, 100)
    assert safe.balance == 1_000  # Unchanged!

    assert ex_bool.require_whole_yen(250) == 250
    with pytest.raises(TypeError):
        ex_bool.require_whole_yen(True)

    w1 = m1.YenWallet("Hana", 5_000)
    w1.deposit(1_000)
    assert w1.balance == 6_000

    w2 = m2.YenWallet("Hana", 5_000)
    w3 = m2.YenWallet("Kenji", 1_000)
    w2.transfer_to(w3, 2_000)
    assert w2.balance == 3_000 and w3.balance == 3_000


def test_debugging_lab_property_recursion_raises_recursion_error() -> None:
    with pytest.raises(RecursionError):
        ex_bug.trigger_getter_recursion()
    with pytest.raises(RecursionError):
        ex_bug.trigger_setter_recursion()
