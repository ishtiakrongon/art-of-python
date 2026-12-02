"""Chapter 7 Debugging Lab: Forgetting super().__init__() in a subclass.

Intentional bug: BrokenHourlyStaff defines its own __init__ without calling
super().__init__(staff_id, name). Construction appears to succeed, then a
base method crashes with AttributeError when reading `self.name`.
"""

from typing import override


class StaffMember:
    def __init__(self, staff_id: str, name: str) -> None:
        self.staff_id = staff_id
        self.name = name

    def calculate_pay(self) -> int:
        return 0

    def badge_line(self) -> str:
        return f"{self.staff_id}: {self.name} -> ¥{self.calculate_pay():,}"


class BrokenHourlyStaff(StaffMember):
    def __init__(self, hourly_rate: int, hours: int) -> None:
        # BUG: Forgot super().__init__(staff_id, name)!
        self.hourly_rate = hourly_rate
        self.hours = hours

    @override
    def calculate_pay(self) -> int:
        return self.hourly_rate * self.hours


def trigger_bug() -> str:
    emp = BrokenHourlyStaff(1500, 6)
    # Crashes inside inherited badge_line() because `self.staff_id` was never
    # initialized on the instance!
    return emp.badge_line()


if __name__ == "__main__":
    trigger_bug()
