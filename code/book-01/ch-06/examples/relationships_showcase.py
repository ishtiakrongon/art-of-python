"""Chapter 6 Example: Dependency, Association, Aggregation & Composition."""

from __future__ import annotations


class CleaningStandard:
    """Used temporarily by a Room (Dependency — never stored on Room)."""

    def __init__(self, base_minutes: int, per_bed_minutes: int) -> None:
        self.base_minutes = base_minutes
        self.per_bed_minutes = per_bed_minutes


class Room:
    def __init__(self, room_id: str, beds: int) -> None:
        self.room_id = room_id
        self.beds = beds

    def estimate_minutes(self, standard: CleaningStandard) -> int:
        """Dependency: uses `standard` only during this method call."""
        return standard.base_minutes + self.beds * standard.per_bed_minutes


class StaffMember:
    def __init__(self, staff_id: str, name: str) -> None:
        self.staff_id = staff_id
        self.name = name


class ChecklistStep:
    """Part owned exclusively by a CleaningOrder (Composition)."""

    def __init__(self, label: str) -> None:
        self.label = label
        self.done = False


class CleaningOrder:
    """Demonstrates Association (room, assignee) and Composition (steps)."""

    def __init__(
        self,
        room: Room,
        assignee: StaffMember,
        step_labels: list[str],
    ) -> None:
        # Association: knows about an existing Room and StaffMember.
        self.room = room
        self.assignee = assignee
        # Composition: creates and owns its ChecklistStep parts privately.
        self._steps: list[ChecklistStep] = [
            ChecklistStep(label) for label in step_labels
        ]

    def step_labels(self) -> tuple[str, ...]:
        return tuple(step.label for step in self._steps)


class ShiftRoster:
    """Aggregation: groups StaffMembers whose lifecycle is independent."""

    def __init__(self, shift_name: str) -> None:
        self.shift_name = shift_name
        self._members: list[StaffMember] = []

    def add_member(self, member: StaffMember) -> None:
        self._members.append(member)

    def member_names(self) -> list[str]:
        return [m.name for m in self._members]


def main() -> None:
    standard = CleaningStandard(base_minutes=15, per_bed_minutes=8)
    room_201 = Room("201", beds=2)
    hana = StaffMember("S-01", "Hana Sato")

    # 1. Dependency
    mins = room_201.estimate_minutes(standard)
    print(f"Estimated time for Room {room_201.room_id}: {mins} min")

    # 2. Association + Composition
    order = CleaningOrder(room_201, hana, ["Strip linens", "Sanitize bath"])
    print(f"Order for {order.room.room_id} -> {order.assignee.name}")
    print(f"Owned steps: {order.step_labels()}")

    # 3. Aggregation: roster can be discarded while `hana` still lives on
    morning = ShiftRoster("Morning")
    morning.add_member(hana)
    print(f"Roster ({morning.shift_name}): {morning.member_names()}")


if __name__ == "__main__":
    main()
