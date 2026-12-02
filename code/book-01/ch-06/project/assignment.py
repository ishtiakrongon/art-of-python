"""Guided Project — Complete Reference: Hotel Room Assignment Engine.

Demonstrates clean object relationships:
- Composition: AssignmentBoard creates and owns its CleaningTask objects.
- Aggregation: AssignmentBoard registers independent Room and StaffMember
  objects whose lifecycles outlive any single shift board.
- Association: Each CleaningTask links a Room with an assigned StaffMember.
- Keyed dict indexes: O(1) expected lookup with strict duplicate-ID guards.
"""

from __future__ import annotations

VALID_PRIORITIES = ("low", "normal", "high")


class Room:
    def __init__(
        self,
        room_id: str,
        floor: int,
        room_type: str,
        needs_cleaning: bool = True,
    ) -> None:
        if not room_id.strip():
            raise ValueError("room_id must not be empty.")
        if floor <= 0:
            raise ValueError("floor must be positive.")
        if not room_type.strip():
            raise ValueError("room_type must not be empty.")

        self.room_id = room_id.strip()
        self.floor = floor
        self.room_type = room_type.strip()
        self.needs_cleaning = needs_cleaning

    def mark_clean(self) -> None:
        self.needs_cleaning = False

    def mark_dirty(self) -> None:
        self.needs_cleaning = True


class StaffMember:
    def __init__(self, staff_id: str, name: str, role: str) -> None:
        if not staff_id.strip():
            raise ValueError("staff_id must not be empty.")
        if not name.strip():
            raise ValueError("name must not be empty.")
        if not role.strip():
            raise ValueError("role must not be empty.")

        self.staff_id = staff_id.strip()
        self.name = name.strip()
        self.role = role.strip()


class CleaningTask:
    """Owned by AssignmentBoard; associates one Room with one StaffMember."""

    def __init__(
        self,
        task_id: str,
        room: Room,
        assignee: StaffMember,
        priority: str = "normal",
    ) -> None:
        if not task_id.strip():
            raise ValueError("task_id must not be empty.")
        if priority not in VALID_PRIORITIES:
            raise ValueError(
                f"priority must be in {VALID_PRIORITIES}, got {priority!r}"
            )

        self.task_id = task_id.strip()
        self.room = room
        self.assignee = assignee
        self.priority = priority
        self.completed = False

    def complete(self) -> None:
        self.completed = True
        self.room.mark_clean()

    def format_row(self) -> str:
        status = "DONE" if self.completed else "OPEN"
        return (
            f"{self.task_id:<7} | Room {self.room.room_id:<4} "
            f"({self.room.room_type:<12}) | "
            f"{self.assignee.name:<12} | "
            f"{self.priority.upper():<6} | {status}"
        )


class AssignmentBoard:
    """Coordinates Rooms, StaffMembers, and owned CleaningTasks."""

    def __init__(self, shift_name: str) -> None:
        if not shift_name.strip():
            raise ValueError("shift_name must not be empty.")
        self.shift_name = shift_name.strip()
        self._rooms: dict[str, Room] = {}
        self._staff: dict[str, StaffMember] = {}
        self._tasks: dict[str, CleaningTask] = {}
        self._active_room_task: dict[str, str] = {}
        self._next_seq = 1

    def register_room(self, room: Room) -> None:
        if room.room_id in self._rooms:
            raise ValueError(f"Duplicate room_id: {room.room_id!r}")
        self._rooms[room.room_id] = room

    def register_staff(self, member: StaffMember) -> None:
        if member.staff_id in self._staff:
            raise ValueError(f"Duplicate staff_id: {member.staff_id!r}")
        self._staff[member.staff_id] = member

    def get_room(self, room_id: str) -> Room:
        if room_id not in self._rooms:
            raise KeyError(f"Unknown room_id: {room_id!r}")
        return self._rooms[room_id]

    def get_staff(self, staff_id: str) -> StaffMember:
        if staff_id not in self._staff:
            raise KeyError(f"Unknown staff_id: {staff_id!r}")
        return self._staff[staff_id]

    def assign_room(
        self,
        room_id: str,
        staff_id: str,
        priority: str = "normal",
    ) -> CleaningTask:
        room = self.get_room(room_id)
        staff = self.get_staff(staff_id)
        if room_id in self._active_room_task:
            existing_id = self._active_room_task[room_id]
            raise ValueError(
                f"Room {room_id!r} already has active task {existing_id!r}."
            )

        task_id = f"T-{self._next_seq:03d}"
        self._next_seq += 1
        task = CleaningTask(task_id, room, staff, priority=priority)
        self._tasks[task_id] = task
        self._active_room_task[room_id] = task_id
        return task

    def complete_task(self, task_id: str) -> None:
        if task_id not in self._tasks:
            raise KeyError(f"Unknown task_id: {task_id!r}")
        task = self._tasks[task_id]
        task.complete()
        self._active_room_task.pop(task.room.room_id, None)

    def tasks_for_staff(self, staff_id: str) -> list[CleaningTask]:
        self.get_staff(staff_id)
        return [
            t for t in self._tasks.values() if t.assignee.staff_id == staff_id
        ]

    def pending_rooms(self) -> list[Room]:
        return [r for r in self._rooms.values() if r.needs_cleaning]

    def render_report(self) -> str:
        header = f"SHIFT ASSIGNMENT BOARD — {self.shift_name}"
        rule = "-" * 64
        lines = [header, rule]
        if not self._tasks:
            lines.append("(No tasks assigned yet)")
        else:
            for task in self._tasks.values():
                lines.append(task.format_row())
        lines.append(rule)
        done = sum(1 for t in self._tasks.values() if t.completed)
        total = len(self._tasks)
        dirty = len(self.pending_rooms())
        lines.append(
            f"Summary: {done}/{total} tasks completed | "
            f"{dirty} room(s) still need cleaning"
        )
        return "\n".join(lines)


def main() -> None:
    board = AssignmentBoard("Morning Shift")
    for room in (
        Room("201", 2, "Deluxe Twin"),
        Room("202", 2, "Standard"),
        Room("305", 3, "Corner Suite"),
    ):
        board.register_room(room)

    board.register_staff(StaffMember("S-01", "Hana Sato", "Housekeeping"))
    board.register_staff(StaffMember("S-02", "Kenji Mori", "Housekeeping"))

    t1 = board.assign_room("201", "S-01", priority="high")
    board.assign_room("202", "S-02", priority="normal")
    board.assign_room("305", "S-01", priority="high")

    board.complete_task(t1.task_id)
    print(board.render_report())


if __name__ == "__main__":
    main()
