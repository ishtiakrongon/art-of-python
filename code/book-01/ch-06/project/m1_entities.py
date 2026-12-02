"""Guided Project — Milestone 1: Cohesive Room & StaffMember entities."""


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


def main() -> None:
    room = Room("201", 2, "Deluxe Twin")
    staff = StaffMember("S-01", "Hana Sato", "Housekeeping")
    print(
        f"Room {room.room_id} ({room.room_type}) dirty={room.needs_cleaning}"
    )
    print(f"Staff {staff.staff_id}: {staff.name} [{staff.role}]")


if __name__ == "__main__":
    main()
