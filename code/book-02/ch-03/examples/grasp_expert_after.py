"""GRASP Information Expert: SeatMap owns its own set[str] seat invariants."""


class SeatMap:
    """Information Expert for O(1) seat validation and atomic reservation."""

    def __init__(self, valid_seats: set[str]) -> None:
        if not valid_seats:
            raise ValueError("SeatMap must define at least one seat.")
        self._valid_seats: frozenset[str] = frozenset(valid_seats)
        self._reserved: set[str] = set()

    @property
    def capacity(self) -> int:
        return len(self._valid_seats)

    @property
    def available_count(self) -> int:
        return len(self._valid_seats) - len(self._reserved)

    def validate_available(self, seats: list[str]) -> tuple[str, ...]:
        if not seats:
            raise ValueError("Must request at least one seat.")
        if len(set(seats)) != len(seats):
            raise ValueError("Duplicate seat codes in request.")
        for seat in seats:
            if seat not in self._valid_seats:
                raise ValueError(f"Unknown seat: {seat!r}")
            if seat in self._reserved:
                raise ValueError(f"Seat {seat!r} is already reserved.")
        return tuple(seats)

    def reserve(self, seats: list[str]) -> tuple[str, ...]:
        checked = self.validate_available(seats)
        self._reserved.update(checked)
        return checked


def main() -> None:
    hall = SeatMap({"A1", "A2", "A3", "B1", "B2", "B3"})
    booked = hall.reserve(["A1", "A2"])
    print(f"Reserved {booked}; remaining seats: {hall.available_count}")


if __name__ == "__main__":
    main()
