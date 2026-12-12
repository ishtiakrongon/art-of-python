"""Composite Org Tree & Iterative BST Index (Chapter 13 Complete Ref)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol


class Comparable(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...
    def __gt__(self, other: Any, /) -> bool: ...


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
    """Composite node containing leaves and nested sub-departments."""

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


@dataclass(slots=True)
class _BstNode[K: Comparable, V]:
    key: K
    value: V
    left: _BstNode[K, V] | None = None
    right: _BstNode[K, V] | None = None


class BinarySearchTree[K: Comparable, V]:
    """Generic BST with iterative insert, lookup, and stack traversal."""

    def __init__(self) -> None:
        self._root: _BstNode[K, V] | None = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, key: K, value: V) -> None:
        if self._root is None:
            self._root = _BstNode(key, value)
            self._size = 1
            return

        curr = self._root
        while True:
            if key < curr.key:
                if curr.left is None:
                    curr.left = _BstNode(key, value)
                    self._size += 1
                    return
                curr = curr.left
            elif key > curr.key:
                if curr.right is None:
                    curr.right = _BstNode(key, value)
                    self._size += 1
                    return
                curr = curr.right
            else:
                curr.value = value
                return

    def get(self, key: K) -> V | None:
        curr = self._root
        while curr is not None:
            if key < curr.key:
                curr = curr.left
            elif key > curr.key:
                curr = curr.right
            else:
                return curr.value
        return None

    def inorder_recursive(self) -> Iterator[tuple[K, V]]:
        def _walk(node: _BstNode[K, V] | None) -> Iterator[tuple[K, V]]:
            if node is None:
                return
            yield from _walk(node.left)
            yield (node.key, node.value)
            yield from _walk(node.right)

        return _walk(self._root)

    def inorder_iterative(self) -> Iterator[tuple[K, V]]:
        stack: list[_BstNode[K, V]] = []
        curr = self._root
        while curr is not None or stack:
            while curr is not None:
                stack.append(curr)
                curr = curr.left
            curr = stack.pop()
            yield (curr.key, curr.value)
            curr = curr.right

    def __iter__(self) -> Iterator[tuple[K, V]]:
        return self.inorder_iterative()


def build_staff_index(root: OrgNode) -> BinarySearchTree[int, StaffLeaf]:
    """Index every StaffLeaf inside any OrgNode tree by employee_id."""
    index: BinarySearchTree[int, StaffLeaf] = BinarySearchTree()
    for staff in root:
        index.insert(staff.employee_id, staff)
    return index


def main() -> None:
    front_desk = DepartmentGroup("Front Desk")
    front_desk.add(StaffLeaf(104, "Hana Sato", "Lead Clerk", 320_000))
    front_desk.add(StaffLeaf(102, "Yuki Tanaka", "Concierge", 290_000))

    housekeeping = DepartmentGroup("Housekeeping")
    housekeeping.add(StaffLeaf(105, "Kenji Mori", "Floor Lead", 280_000))

    operations = DepartmentGroup("Operations")
    operations.add(front_desk)
    operations.add(housekeeping)

    hotel = DepartmentGroup("Sakura Hotel")
    hotel.add(StaffLeaf(101, "Ren Takahashi", "General Manager", 520_000))
    hotel.add(operations)

    print(
        f"{hotel.name} -> {hotel.headcount()} staff, "
        f"total budget ¥{hotel.total_budget():,}"
    )
    index = build_staff_index(hotel)
    print("Sorted Staff Directory (via Iterative BST):")
    for emp_id, staff in index:
        print(f"  #{emp_id} | {staff.name:<14} | {staff.role}")


if __name__ == "__main__":
    main()
