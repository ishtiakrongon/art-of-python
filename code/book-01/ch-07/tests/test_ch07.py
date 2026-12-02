"""Pytest verification suite for Book 1, Chapter 7."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH07_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH07_DIR / "project"
EXAMPLES_DIR = CH07_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


m1 = load_module(PROJECT_DIR / "m1_inheritance_hierarchy.py", "b01_c07_m1")
policies = load_module(
    PROJECT_DIR / "payroll_policies.py", "b01_c07_payroll_policies"
)
ex_basic = load_module(
    EXAMPLES_DIR / "basic_inheritance_override.py", "b01_c07_ex_basic"
)
ex_lsp = load_module(EXAMPLES_DIR / "broken_lsp_demo.py", "b01_c07_ex_lsp")
ex_comp = load_module(
    EXAMPLES_DIR / "composition_refactor.py", "b01_c07_ex_comp"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "missing_super_init_bug.py", "b01_c07_ex_bug"
)


@pytest.mark.parametrize(
    "member",
    [
        m1.StaffMember("S-00", "Base Staff", "Support"),
        m1.SalariedStaff("S-01", "Hana Sato", "Front Desk", 16000),
        m1.HourlyStaff("S-02", "Kenji Mori", "Housekeeping", 1500, 10),
        m1.HourlyStaff("S-03", "Yuki Tanaka", "Concierge", 1800, 0),
    ],
)
def test_inheritance_subclasses_are_substitutable(member) -> None:
    """Shared LSP test: every StaffMember subclass honors base contract."""
    assert isinstance(member, m1.StaffMember)
    pay = member.calculate_pay()
    assert isinstance(pay, int)
    assert pay >= 0
    assert member.name in member.format_line()


def test_m1_overtime_and_total() -> None:
    hana = m1.SalariedStaff("S-01", "Hana Sato", "Front Desk", 16000)
    # 8 * 1500 = 12000; OT rate = 1875; 2 * 1875 = 3750 -> 15750
    kenji = m1.HourlyStaff("S-02", "Kenji Mori", "Housekeeping", 1500, 10)
    assert kenji.calculate_pay() == 15750
    assert m1.total_payroll([hana, kenji]) == 31750


@pytest.mark.parametrize(
    "policy",
    [
        policies.PayPolicy(),
        policies.SalariedPolicy(16000),
        policies.HourlyPolicy(1500, 10),
        policies.NightShiftBonusPolicy(policies.SalariedPolicy(16000), 2500),
        policies.NightShiftBonusPolicy(policies.HourlyPolicy(1800, 0), 2000),
    ],
)
def test_all_pay_policies_honor_substitutability_contract(policy) -> None:
    pay = policy.calculate()
    assert isinstance(pay, int)
    assert pay >= 0
    assert isinstance(policy.describe(), str)
    assert len(policy.describe()) > 0


def test_night_shift_bonus_skips_when_base_pay_zero() -> None:
    zero_night = policies.NightShiftBonusPolicy(
        policies.HourlyPolicy(1800, 0), bonus=2000
    )
    assert zero_night.calculate() == 0

    salaried_night = policies.NightShiftBonusPolicy(
        policies.SalariedPolicy(16000), bonus=2500
    )
    assert salaried_night.calculate() == 18500


def test_runtime_policy_switch_preserves_employee_identity() -> None:
    emp = policies.StaffMember(
        "S-01", "Hana Sato", "Front Desk", policies.HourlyPolicy(1600, 8)
    )
    original_id = id(emp)
    assert emp.calculate_pay() == 12800

    emp.change_policy(policies.SalariedPolicy(18000))
    assert id(emp) == original_id
    assert emp.calculate_pay() == 18000


def test_report_renders_all_policies_and_total() -> None:
    roster = [
        policies.StaffMember(
            "S-01",
            "Hana Sato",
            "Front Desk",
            policies.NightShiftBonusPolicy(
                policies.SalariedPolicy(16000), 2500
            ),
        ),
        policies.StaffMember(
            "S-02",
            "Kenji Mori",
            "Housekeeping",
            policies.HourlyPolicy(1500, 10),
        ),
    ]
    report = policies.render_payroll_report(roster)
    assert "MULTI-POLICY PAYROLL REPORT" in report
    assert "Salaried + Night" in report
    assert "¥34,250" in report


def test_invalid_policy_inputs_rejected() -> None:
    with pytest.raises(ValueError):
        policies.SalariedPolicy(-1)
    with pytest.raises(ValueError):
        policies.HourlyPolicy(-100, 8)
    with pytest.raises(ValueError):
        policies.NightShiftBonusPolicy(policies.SalariedPolicy(1000), -50)


def test_examples_and_lsp_violation() -> None:
    s = ex_basic.SalariedStaff("S-01", "Hana", 15000)
    assert s.calculate_pay() == 15000

    broken = ex_lsp.BrokenPenaltyStaff("Rogue", base_pay=5000, penalty=9000)
    with pytest.raises(ValueError, match="Contract violation"):
        ex_lsp.total_shift_payroll([broken])

    hana = ex_comp.Employee("S-01", "Hana", ex_comp.HourlyPolicy(1600, 8))
    assert hana.calculate_pay() == 12800
    hana.switch_policy(ex_comp.SalariedPolicy(18000))
    assert hana.calculate_pay() == 18000


def test_debugging_lab_missing_super_init_raises_attribute_error() -> None:
    with pytest.raises(AttributeError, match="staff_id"):
        ex_bug.trigger_bug()
