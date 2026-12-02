"""Guided Project — Complete Reference: Hotel Shift Payroll Calculator.

Fictional whole-yen, whole-hour shift payroll model for teaching Chapter 1.
Policy:
- Standard shift is up to 8 whole hours at `hourly_rate`.
- Hours beyond 8 earn a 25% whole-yen overtime premium (integer division).
- Fixed shift `allowance` (e.g. commute/meal) applies only if hours > 0.
"""

STANDARD_SHIFT_HOURS = 8
OVERTIME_BONUS_PERCENT = 25


class Employee:
    def __init__(
        self,
        name: str,
        role: str,
        hourly_rate: int,
        hours_worked: int,
        allowance: int = 0,
    ) -> None:
        if not name.strip():
            raise ValueError("Employee name must not be empty.")
        if hourly_rate < 0:
            raise ValueError("hourly_rate must be non-negative.")
        if hours_worked < 0:
            raise ValueError("hours_worked must be non-negative.")
        if allowance < 0:
            raise ValueError("allowance must be non-negative.")

        self.name = name.strip()
        self.role = role.strip()
        self.hourly_rate = hourly_rate
        self.hours_worked = hours_worked
        self.allowance = allowance

    def regular_hours(self) -> int:
        return min(self.hours_worked, STANDARD_SHIFT_HOURS)

    def overtime_hours(self) -> int:
        return max(0, self.hours_worked - STANDARD_SHIFT_HOURS)

    def calculate_pay(self) -> int:
        if self.hours_worked == 0:
            return 0

        base_pay = self.hourly_rate * self.regular_hours()
        overtime_rate = (
            self.hourly_rate * (100 + OVERTIME_BONUS_PERCENT)
        ) // 100
        overtime_pay = overtime_rate * self.overtime_hours()
        return base_pay + overtime_pay + self.allowance

    def format_line(self) -> str:
        return (
            f"{self.name:<14} | {self.role:<12} | "
            f"{self.regular_hours():>2}h +{self.overtime_hours():>2}h OT | "
            f"¥{self.calculate_pay():>7,}"
        )


def total_payroll(employees: list[Employee]) -> int:
    total = 0
    for employee in employees:
        total += employee.calculate_pay()
    return total


def render_payroll_report(employees: list[Employee]) -> str:
    lines = [
        "HOTEL SHIFT PAYROLL SUMMARY",
        "-" * 54,
    ]
    for employee in employees:
        lines.append(employee.format_line())
    lines.append("-" * 54)
    lines.append(
        f"TOTAL ({len(employees)} staff): ¥{total_payroll(employees):,}"
    )
    return "\n".join(lines)


def main() -> None:
    shift_staff = [
        Employee("Hana Sato", "Front Desk", 1600, 10, allowance=1200),
        Employee("Kenji Mori", "Housekeeping", 1500, 6, allowance=800),
        Employee("Yuki Tanaka", "Concierge", 1800, 0, allowance=1000),
    ]
    print(render_payroll_report(shift_staff))


if __name__ == "__main__":
    main()
