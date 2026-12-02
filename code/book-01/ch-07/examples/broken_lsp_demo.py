"""Chapter 7 Example: Liskov Substitutability violation in action.

Base contract: `StaffMember.calculate_pay()` always returns a non-negative
whole-yen integer (>= 0) without raising errors for any valid instance.
`PenaltyStaff` breaks that contract by returning negative pay!
"""

from typing import override


class StaffMember:
    def __init__(self, name: str) -> None:
        self.name = name

    def calculate_pay(self) -> int:
        """Contract: always returns an integer >= 0."""
        return 0


class RegularStaff(StaffMember):
    def __init__(self, name: str, pay: int) -> None:
        super().__init__(name)
        if pay < 0:
            raise ValueError("pay must be non-negative.")
        self.pay = pay

    @override
    def calculate_pay(self) -> int:
        return self.pay


class BrokenPenaltyStaff(StaffMember):
    """VIOLATES LSP: returns a negative number, breaking caller invariants."""

    def __init__(self, name: str, base_pay: int, penalty: int) -> None:
        super().__init__(name)
        self.base_pay = base_pay
        self.penalty = penalty

    @override
    def calculate_pay(self) -> int:
        return self.base_pay - self.penalty  # Can go negative!


def total_shift_payroll(roster: list[StaffMember]) -> int:
    total = 0
    for member in roster:
        pay = member.calculate_pay()
        if pay < 0:
            raise ValueError(
                f"Contract violation: {member.name} returned negative pay "
                f"({pay})."
            )
        total += pay
    return total


def main() -> None:
    good_roster: list[StaffMember] = [
        RegularStaff("Hana Sato", 14000),
        RegularStaff("Kenji Mori", 9800),
    ]
    print(f"Valid roster total: ¥{total_shift_payroll(good_roster):,}")


if __name__ == "__main__":
    main()
