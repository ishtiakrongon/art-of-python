"""Chapter 7 Example: Clean single inheritance with super() and @override."""

from typing import override


class StaffMember:
    def __init__(self, staff_id: str, name: str) -> None:
        if not staff_id.strip() or not name.strip():
            raise ValueError("staff_id and name must not be empty.")
        self.staff_id = staff_id.strip()
        self.name = name.strip()

    def calculate_pay(self) -> int:
        return 0

    def pay_slip(self) -> str:
        return (
            f"{self.staff_id} | {self.name:<12} | ¥{self.calculate_pay():,}"
        )


class SalariedStaff(StaffMember):
    def __init__(self, staff_id: str, name: str, shift_salary: int) -> None:
        super().__init__(staff_id, name)
        if shift_salary < 0:
            raise ValueError("shift_salary must be non-negative.")
        self.shift_salary = shift_salary

    @override
    def calculate_pay(self) -> int:
        return self.shift_salary


class HourlyStaff(StaffMember):
    def __init__(
        self,
        staff_id: str,
        name: str,
        hourly_rate: int,
        hours: int,
    ) -> None:
        super().__init__(staff_id, name)
        if hourly_rate < 0 or hours < 0:
            raise ValueError("hourly_rate and hours must be non-negative.")
        self.hourly_rate = hourly_rate
        self.hours = hours

    @override
    def calculate_pay(self) -> int:
        return self.hourly_rate * self.hours


def main() -> None:
    roster: list[StaffMember] = [
        SalariedStaff("S-01", "Hana Sato", shift_salary=16000),
        HourlyStaff("S-02", "Kenji Mori", hourly_rate=1500, hours=7),
    ]
    for member in roster:
        print(member.pay_slip())


if __name__ == "__main__":
    main()
