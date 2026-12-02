"""Chapter 6 Example: The 'God-Class' anti-pattern before decomposition.

When one HotelManager holds raw tuples/lists for rooms, staff, and tasks,
every rule gets tangled together and lookups degrade into O(n) linear scans.
"""


class BloatedHotelManager:
    def __init__(self) -> None:
        self.rooms: list[tuple[str, int, bool]] = []
        self.staff: list[tuple[str, str]] = []
        self.assignments: list[tuple[str, str]] = []

    def add_room(self, room_id: str, floor: int) -> None:
        self.rooms.append((room_id, floor, True))

    def add_staff(self, staff_id: str, name: str) -> None:
        self.staff.append((staff_id, name))

    def assign_cleaning(self, room_id: str, staff_id: str) -> None:
        # Linear scan #1: check if room exists
        if not any(r[0] == room_id for r in self.rooms):
            raise KeyError(f"Unknown room: {room_id}")
        # Linear scan #2: check if staff exists
        if not any(s[0] == staff_id for s in self.staff):
            raise KeyError(f"Unknown staff: {staff_id}")
        self.assignments.append((room_id, staff_id))

    def count_tasks_for_staff(self, staff_id: str) -> int:
        return sum(1 for _, sid in self.assignments if sid == staff_id)


def main() -> None:
    mgr = BloatedHotelManager()
    mgr.add_room("201", 2)
    mgr.add_staff("S-01", "Hana Sato")
    mgr.assign_cleaning("201", "S-01")
    print(f"Tasks for S-01: {mgr.count_tasks_for_staff('S-01')}")


if __name__ == "__main__":
    main()
