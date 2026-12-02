"""Chapter 6 Debugging Lab: Silent dict overwrite when registering duplicates.

Intentional bug: `register_room` blindly writes `self._rooms[room_id] = ...`
without checking whether `room_id` already exists. Registering a duplicate
room ID silently erases the first room's data!
"""


class BrokenRoomRegistry:
    def __init__(self) -> None:
        self._rooms: dict[str, str] = {}

    def register_room(self, room_id: str, room_type: str) -> None:
        # BUG: No duplicate check! Existing entry is silently overwritten.
        self._rooms[room_id] = room_type

    def room_count(self) -> int:
        return len(self._rooms)

    def get_type(self, room_id: str) -> str:
        return self._rooms[room_id]


def trigger_bug() -> None:
    registry = BrokenRoomRegistry()
    registry.register_room("201", "Deluxe Suite")
    # Typo: meant to register "202", accidentally reused "201"
    registry.register_room("201", "Standard Single")

    # Downstream invariant fails far away from the buggy write!
    if (
        registry.room_count() != 2
        or registry.get_type("201") != "Deluxe Suite"
    ):
        raise RuntimeError(
            "Silent overwrite detected: expected 2 rooms with 201='Deluxe "
            f"Suite', got {registry.room_count()} room(s) with "
            f"201={registry.get_type('201')!r}."
        )


if __name__ == "__main__":
    trigger_bug()
