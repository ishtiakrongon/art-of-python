"""Guided Project — Milestone 1: Repetitive Manual @property Baseline."""


class RoomBookingManual:
    """Before descriptors: 40+ lines of copy-pasted property boilerplate."""

    def __init__(
        self, guest_name: str, room_code: str, nights: int, guests: int
    ) -> None:
        self.guest_name = guest_name
        self.room_code = room_code
        self.nights = nights
        self.guests = guests

    @property
    def guest_name(self) -> str:
        return self._guest_name

    @guest_name.setter
    def guest_name(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("guest_name must be a non-empty string.")
        self._guest_name = value.strip()

    @property
    def room_code(self) -> str:
        return self._room_code

    @room_code.setter
    def room_code(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("room_code must be a non-empty string.")
        self._room_code = value.strip()

    @property
    def nights(self) -> int:
        return self._nights

    @nights.setter
    def nights(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("nights must be an int.")
        if not (1 <= value <= 30):
            raise ValueError("nights must be between 1 and 30.")
        self._nights = value

    @property
    def guests(self) -> int:
        return self._guests

    @guests.setter
    def guests(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("guests must be an int.")
        if not (1 <= value <= 4):
            raise ValueError("guests must be between 1 and 4.")
        self._guests = value


def main() -> None:
    b = RoomBookingManual("  Hana Sato ", "R-301", 3, 2)
    print(f"{b.guest_name} in {b.room_code} for {b.nights} nights")


if __name__ == "__main__":
    main()
