"""Guided Project — Milestone 2: Keyed O(1) AssignmentBoard registries."""

from __future__ import annotations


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


class AssignmentBoard:
    """Indexes rooms and staff in keyed dicts with duplicate protection."""

    def __init__(self, shift_name: str) -> None:
        if not shift_name.strip():
            raise ValueError("shift_name must not be empty.")
        self.shift_name = shift_name.strip()
        self._rooms: dict[str, Room] = {}
        self._staff: dict[str, StaffMember] = {}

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


def main() -> None:
    board = AssignmentBoard("Morning Shift")
    board.register_room(Room("201", 2, "Deluxe Twin"))
    board.register_staff(StaffMember("S-01", "Hana Sato", "Housekeeping"))
    print(f"Board: {board.shift_name}")
    print(f"Found room: {board.get_room('201').room_type}")
    print(f"Found staff: {board.get_staff('S-01').name}")


if __name__ == "__main__":
    main()
