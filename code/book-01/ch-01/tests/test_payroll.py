"""Pytest verification suite for Book 1, Chapter 1 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH01_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH01_DIR / "project"
EXAMPLES_DIR = CH01_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


payroll = load_module(PROJECT_DIR / "payroll.py", "b01_c01_payroll")
m1 = load_module(PROJECT_DIR / "m1_procedural.py", "b01_c01_m1")
m2 = load_module(PROJECT_DIR / "m2_employee_class.py", "b01_c01_m2")
m3 = load_module(PROJECT_DIR / "m3_allowances.py", "b01_c01_m3")
ex_proc = load_module(
    EXAMPLES_DIR / "procedural_payroll.py", "b01_c01_ex_proc"
)
ex_emp = load_module(EXAMPLES_DIR / "first_employee.py", "b01_c01_ex_emp")
ex_fn = load_module(EXAMPLES_DIR / "when_function_wins.py", "b01_c01_ex_fn")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "missing_self_bug.py", "b01_c01_ex_bug"
)


def test_regular_shift_with_allowance() -> None:
    kenji = payroll.Employee("Kenji Mori", "Housekeeping", 1500, 6, 800)
    assert kenji.regular_hours() == 6
    assert kenji.overtime_hours() == 0
    # 1500 * 6 + 800 = 9800
    assert kenji.calculate_pay() == 9800


def test_overtime_shift_calculation() -> None:
    hana = payroll.Employee("Hana Sato", "Front Desk", 1600, 10, 1200)
    assert hana.regular_hours() == 8
    assert hana.overtime_hours() == 2
    # Regular: 1600 * 8 = 12800
    # Overtime rate: 1600 * 125 // 100 = 2000 -> 2000 * 2 = 4000
    # Allowance: 1200 -> Total = 18000
    assert hana.calculate_pay() == 18000


def test_zero_hours_receives_no_allowance() -> None:
    yuki = payroll.Employee("Yuki Tanaka", "Concierge", 1800, 0, 1000)
    assert yuki.calculate_pay() == 0


def test_instances_have_independent_state() -> None:
    hana = payroll.Employee("Hana Sato", "Front Desk", 1600, 8, 1200)
    kenji = payroll.Employee("Kenji Mori", "Housekeeping", 1500, 6, 800)

    assert hana is not kenji
    kenji.hours_worked = 10
    assert hana.hours_worked == 8
    assert hana.calculate_pay() == 14000
    assert kenji.calculate_pay() == 16550


def test_total_payroll_aggregates_all_employees() -> None:
    staff = [
        payroll.Employee("Hana Sato", "Front Desk", 1600, 10, 1200),
        payroll.Employee("Kenji Mori", "Housekeeping", 1500, 6, 800),
        payroll.Employee("Yuki Tanaka", "Concierge", 1800, 0, 1000),
    ]
    assert payroll.total_payroll(staff) == 27800
    assert payroll.total_payroll([]) == 0


def test_payroll_report_contains_all_staff_and_total() -> None:
    staff = [
        payroll.Employee("Hana Sato", "Front Desk", 1600, 10, 1200),
        payroll.Employee("Kenji Mori", "Housekeeping", 1500, 6, 800),
    ]
    report = payroll.render_payroll_report(staff)
    assert "Hana Sato" in report
    assert "Kenji Mori" in report
    assert "¥27,800" in report


@pytest.mark.parametrize(
    ("name", "rate", "hours", "allowance"),
    [
        ("   ", 1600, 8, 0),
        ("Hana", -100, 8, 0),
        ("Hana", 1600, -1, 0),
        ("Hana", 1600, 8, -500),
    ],
)
def test_invalid_inputs_raise_value_error(
    name: str, rate: int, hours: int, allowance: int
) -> None:
    with pytest.raises(ValueError):
        payroll.Employee(name, "Staff", rate, hours, allowance)


def test_milestone_parity_and_examples() -> None:
    assert m1.calculate_employee_pay(1600, 8, 1200) == 14000
    emp_m2 = m2.Employee("Hana Sato", "Front Desk", 1600, 8, 1200)
    assert emp_m2.calculate_pay() == 14000
    emp_m3 = m3.Employee("Hana Sato", "Front Desk", 1600, 10, 1200)
    assert emp_m3.calculate_pay() == 18000

    hana_dict: dict[str, str | int] = {
        "name": "Hana Sato",
        "role": "Front Desk",
        "hourly_rate": 1600,
        "hours_worked": 8,
        "allowance": 1200,
    }
    assert ex_proc.calculate_pay(hana_dict) == 14000
    hana_obj = ex_emp.Employee("Hana Sato", "Front Desk", 1600, 8, 1200)
    assert hana_obj.calculate_pay() == ex_emp.Employee.calculate_pay(hana_obj)
    assert ex_fn.add_consumption_tax(12000) == 13200


def test_debugging_lab_missing_self_raises_type_error() -> None:
    with pytest.raises(TypeError):
        ex_bug.trigger_bug()
