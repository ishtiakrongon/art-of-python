"""Milestone 2: Lazy tree iteration with __iter__ and yield from."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol


class OrgNode(Protocol):
    @property
    def name(self) -> str: ...
    def total_budget(self) -> int: ...
    def headcount(self) -> int: ...
    def __iter__(self) -> Iterator[StaffLeaf]: ...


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

    def __iter__(self) -> Iterator[StaffLeaf]:
        yield self


class DepartmentGroup:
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

    def __iter__(self) -> Iterator[StaffLeaf]:
        for member in self._members:
            yield from member


def main() -> None:
    ops = DepartmentGroup("Operations")
    ops.add(StaffLeaf(104, "Kenji Mori", "Housekeeping", 270_000))
    ops.add(StaffLeaf(102, "Hana Sato", "Front Desk", 320_000))

    for staff in ops:
        print(f"#{staff.employee_id} {staff.name} ({staff.role})")


if __name__ == "__main__":
    main()
