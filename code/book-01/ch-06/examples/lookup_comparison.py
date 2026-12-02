"""Chapter 6 Example: O(n) linear list scan vs. O(1) expected dict lookup."""


class SimpleRoom:
    def __init__(self, room_id: str, floor: int) -> None:
        self.room_id = room_id
        self.floor = floor


def find_room_linear(rooms: list[SimpleRoom], target_id: str) -> SimpleRoom:
    """Checks rooms one by one — O(n) worst-case time."""
    for room in rooms:
        if room.room_id == target_id:
            return room
    raise KeyError(f"Room not found: {target_id}")


def find_room_indexed(
    rooms_by_id: dict[str, SimpleRoom], target_id: str
) -> SimpleRoom:
    """Direct hash lookup by room_id — O(1) expected time."""
    if target_id not in rooms_by_id:
        raise KeyError(f"Room not found: {target_id}")
    return rooms_by_id[target_id]


def main() -> None:
    room_list = [
        SimpleRoom(f"{floor}0{n}", floor)
        for floor in range(2, 6)
        for n in range(1, 6)
    ]
    room_index = {room.room_id: room for room in room_list}

    found_a = find_room_linear(room_list, "505")
    found_b = find_room_indexed(room_index, "505")
    print(f"Linear found:  Room {found_a.room_id} (Floor {found_a.floor})")
    print(f"Indexed found: Room {found_b.room_id} (Floor {found_b.floor})")


if __name__ == "__main__":
    main()
