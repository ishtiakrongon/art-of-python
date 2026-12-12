"""Milestone 1: Composite org chart (OrgNode Protocol, Leaf & Group)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class OrgNode(Protocol):
    @property
    def name(self) -> str: ...
    def total_budget(self) -> int: ...
    def headcount(self) -> int: ...


@dataclass(frozen=True, slots=True)
class StaffLeaf:
    employee_id: int
    name: str
    role: str
    monthly_salary: int

    def __post_init__(self) -> None:
        if self.employee_id <= 0:
            raise ValueError("employee_id must be positive.")
        if not self.name.strip():
            raise ValueError("Staff name must not be blank.")
        if self.monthly_salary < 0:
            raise ValueError("monthly_salary must be non-negative.")

    def total_budget(self) -> int:
        return self.monthly_salary

    def headcount(self) -> int:
        return 1


class DepartmentGroup:
    """Composite node holding StaffLeaf entries or nested DepartmentGroups."""

    def __init__(self, name: str) -> None:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("Department name must not be blank.")
        self.name = cleaned
        self._members: list[OrgNode] = []

    def add(self, node: OrgNode) -> None:
        self._members.append(node)

    def total_budget(self) -> int:
        return sum(member.total_budget() for member in self._members)

    def headcount(self) -> int:
        return sum(member.headcount() for member in self._members)


def main() -> None:
    front_desk = DepartmentGroup("Front Desk")
    front_desk.add(StaffLeaf(102, "Hana Sato", "Lead Clerk", 320_000))
    front_desk.add(StaffLeaf(105, "Yuki Tanaka", "Concierge", 290_000))

    hotel = DepartmentGroup("Sakura Hotel")
    hotel.add(front_desk)
    hotel.add(StaffLeaf(101, "Ren Takahashi", "General Manager", 520_000))

    print(
        f"{hotel.name}: {hotel.headcount()} staff, "
        f"¥{hotel.total_budget():,}/mo"
    )


if __name__ == "__main__":
    main()
