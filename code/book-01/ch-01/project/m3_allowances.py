"""Guided Project — Milestone 3: Zero-hour policy, overtime & validation."""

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
