"""Chapter 7 Example: Refactoring inheritance into composable pay policies."""

from typing import override


class PayPolicy:
    def label(self) -> str:
        return "Unpaid"

    def calculate(self) -> int:
        return 0


class SalariedPolicy(PayPolicy):
    def __init__(self, shift_salary: int) -> None:
        if shift_salary < 0:
            raise ValueError("shift_salary must be non-negative.")
        self.shift_salary = shift_salary

    @override
    def label(self) -> str:
        return "Salaried"

    @override
    def calculate(self) -> int:
        return self.shift_salary


class HourlyPolicy(PayPolicy):
    def __init__(self, hourly_rate: int, hours: int) -> None:
        if hourly_rate < 0 or hours < 0:
            raise ValueError("hourly_rate and hours must be non-negative.")
        self.hourly_rate = hourly_rate
        self.hours = hours

    @override
    def label(self) -> str:
        return f"Hourly ({self.hours}h)"

    @override
    def calculate(self) -> int:
        return self.hourly_rate * self.hours


class Employee:
    """Delegates pay calculation via composition instead of subclassing."""

    def __init__(
        self, staff_id: str, name: str, pay_policy: PayPolicy
    ) -> None:
        self.staff_id = staff_id
        self.name = name
        self.pay_policy = pay_policy

    def calculate_pay(self) -> int:
        return self.pay_policy.calculate()

    def switch_policy(self, new_policy: PayPolicy) -> None:
        self.pay_policy = new_policy


def main() -> None:
    hana = Employee("S-01", "Hana Sato", HourlyPolicy(1600, 8))
    print(f"Before promotion: {hana.name} -> ¥{hana.calculate_pay():,}")

    # Same Employee object, new pay policy — impossible with inheritance!
    hana.switch_policy(SalariedPolicy(18000))
    print(f"After promotion:  {hana.name} -> ¥{hana.calculate_pay():,}")


if __name__ == "__main__":
    main()
