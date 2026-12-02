"""Guided Project — Complete Reference: Multi-Policy Payroll Engine.

Refactors rigid StaffMember subclasses into composable PayPolicy objects so:
- Any employee can switch pay policies at runtime without recreating identity.
- Bonus policies wrap any base policy without combinatorial class explosion.
- Every PayPolicy honors the same Liskov contract: calculate() -> int >= 0.
"""

from typing import override

STANDARD_HOURS = 8
OVERTIME_PERCENT = 25


class PayPolicy:
    """Base contract: calculate() always returns a non-negative integer."""

    def describe(self) -> str:
        return "Unpaid"

    def calculate(self) -> int:
        return 0


class SalariedPolicy(PayPolicy):
    def __init__(self, shift_salary: int) -> None:
        if shift_salary < 0:
            raise ValueError("shift_salary must be non-negative.")
        self.shift_salary = shift_salary

    @override
    def describe(self) -> str:
        return "Salaried"

    @override
    def calculate(self) -> int:
        return self.shift_salary


class HourlyPolicy(PayPolicy):
    def __init__(self, hourly_rate: int, hours_worked: int) -> None:
        if hourly_rate < 0 or hours_worked < 0:
            raise ValueError(
                "hourly_rate and hours_worked must be non-negative."
            )
        self.hourly_rate = hourly_rate
        self.hours_worked = hours_worked

    @override
    def describe(self) -> str:
        return f"Hourly ({self.hours_worked}h)"

    @override
    def calculate(self) -> int:
        regular = min(self.hours_worked, STANDARD_HOURS)
        overtime = max(0, self.hours_worked - STANDARD_HOURS)
        ot_rate = (self.hourly_rate * (100 + OVERTIME_PERCENT)) // 100
        return regular * self.hourly_rate + overtime * ot_rate


class NightShiftBonusPolicy(PayPolicy):
    """Composes with ANY inner PayPolicy to add a night-shift stipend."""

    def __init__(self, inner: PayPolicy, bonus: int) -> None:
        if bonus < 0:
            raise ValueError("bonus must be non-negative.")
        self.inner = inner
        self.bonus = bonus

    @override
    def describe(self) -> str:
        return f"{self.inner.describe()} + Night"

    @override
    def calculate(self) -> int:
        base_pay = self.inner.calculate()
        if base_pay == 0:
            return 0
        return base_pay + self.bonus


class StaffMember:
    """Owns identity; delegates pay math to its current PayPolicy."""

    def __init__(
        self,
        staff_id: str,
        name: str,
        role: str,
        pay_policy: PayPolicy,
    ) -> None:
        if not staff_id.strip() or not name.strip() or not role.strip():
            raise ValueError("staff_id, name, and role must not be empty.")
        self.staff_id = staff_id.strip()
        self.name = name.strip()
        self.role = role.strip()
        self.pay_policy = pay_policy

    def change_policy(self, new_policy: PayPolicy) -> None:
        self.pay_policy = new_policy

    def calculate_pay(self) -> int:
        return self.pay_policy.calculate()

    def format_line(self) -> str:
        return (
            f"{self.staff_id} | {self.name:<12} | {self.role:<12} | "
            f"{self.pay_policy.describe():<20} | ¥{self.calculate_pay():>7,}"
        )


def total_payroll(roster: list[StaffMember]) -> int:
    return sum(member.calculate_pay() for member in roster)


def render_payroll_report(roster: list[StaffMember]) -> str:
    rule = "-" * 69
    lines = ["MULTI-POLICY PAYROLL REPORT", rule]
    for member in roster:
        lines.append(member.format_line())
    lines.append(rule)
    lines.append(f"TOTAL ({len(roster)} staff): ¥{total_payroll(roster):,}")
    return "\n".join(lines)


def main() -> None:
    hana = StaffMember(
        "S-01",
        "Hana Sato",
        "Front Desk",
        NightShiftBonusPolicy(SalariedPolicy(16000), bonus=2500),
    )
    kenji = StaffMember(
        "S-02",
        "Kenji Mori",
        "Housekeeping",
        HourlyPolicy(hourly_rate=1500, hours_worked=10),
    )
    yuki = StaffMember(
        "S-03",
        "Yuki Tanaka",
        "Concierge",
        NightShiftBonusPolicy(HourlyPolicy(1800, 0), bonus=2000),
    )
    print(render_payroll_report([hana, kenji, yuki]))


if __name__ == "__main__":
    main()
