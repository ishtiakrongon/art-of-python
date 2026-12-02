"""Guided Project — Milestone 1: Inheritance hierarchy with @override."""

from typing import override

STANDARD_HOURS = 8
OVERTIME_PERCENT = 25


class StaffMember:
    """Base contract: calculate_pay() always returns an integer >= 0."""

    def __init__(self, staff_id: str, name: str, role: str) -> None:
        if not staff_id.strip() or not name.strip() or not role.strip():
            raise ValueError("staff_id, name, and role must not be empty.")
        self.staff_id = staff_id.strip()
        self.name = name.strip()
        self.role = role.strip()

    def policy_label(self) -> str:
        return "Unpaid"

    def calculate_pay(self) -> int:
        return 0

    def format_line(self) -> str:
        return (
            f"{self.staff_id} | {self.name:<12} | {self.role:<12} | "
            f"{self.policy_label():<18} | ¥{self.calculate_pay():>7,}"
        )


class SalariedStaff(StaffMember):
    def __init__(
        self,
        staff_id: str,
        name: str,
        role: str,
        shift_salary: int,
    ) -> None:
        super().__init__(staff_id, name, role)
        if shift_salary < 0:
            raise ValueError("shift_salary must be non-negative.")
        self.shift_salary = shift_salary

    @override
    def policy_label(self) -> str:
        return "Salaried"

    @override
    def calculate_pay(self) -> int:
        return self.shift_salary


class HourlyStaff(StaffMember):
    def __init__(
        self,
        staff_id: str,
        name: str,
        role: str,
        hourly_rate: int,
        hours_worked: int,
    ) -> None:
        super().__init__(staff_id, name, role)
        if hourly_rate < 0 or hours_worked < 0:
            raise ValueError(
                "hourly_rate and hours_worked must be non-negative."
            )
        self.hourly_rate = hourly_rate
        self.hours_worked = hours_worked

    @override
    def policy_label(self) -> str:
        return f"Hourly ({self.hours_worked}h)"

    @override
    def calculate_pay(self) -> int:
        regular = min(self.hours_worked, STANDARD_HOURS)
        overtime = max(0, self.hours_worked - STANDARD_HOURS)
        ot_rate = (self.hourly_rate * (100 + OVERTIME_PERCENT)) // 100
        return regular * self.hourly_rate + overtime * ot_rate


def total_payroll(roster: list[StaffMember]) -> int:
    return sum(member.calculate_pay() for member in roster)


def main() -> None:
    roster: list[StaffMember] = [
        SalariedStaff("S-01", "Hana Sato", "Front Desk", shift_salary=16000),
        HourlyStaff("S-02", "Kenji Mori", "Housekeeping", 1500, 10),
    ]
    for member in roster:
        print(member.format_line())
    print(f"Total: ¥{total_payroll(roster):,}")


if __name__ == "__main__":
    main()
