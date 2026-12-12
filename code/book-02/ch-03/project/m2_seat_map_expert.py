"""Milestone 2: Extracting SeatMap as GRASP Information Expert (O(1) sets)."""


class SeatUnavailableError(Exception):
    """Raised when a seat code is invalid, duplicated, or already taken."""


class SeatMap:
    """Cohesive Information Expert enforcing seat & capacity invariants."""

    def __init__(self, seat_codes: set[str]) -> None:
        if not seat_codes:
            raise ValueError("SeatMap requires at least one valid seat.")
        self._valid: frozenset[str] = frozenset(seat_codes)
        self._reserved: set[str] = set()

    @property
    def capacity(self) -> int:
        return len(self._valid)

    @property
    def reserved_count(self) -> int:
        return len(self._reserved)

    @property
    def available_count(self) -> int:
        return self.capacity - self.reserved_count

    def is_available(self, seat_code: str) -> bool:
        return seat_code in self._valid and seat_code not in self._reserved

    def validate_batch(self, seat_codes: list[str]) -> tuple[str, ...]:
        if not seat_codes:
            raise ValueError("At least one seat must be requested.")
        if len(set(seat_codes)) != len(seat_codes):
            raise SeatUnavailableError("Duplicate seats in a single booking.")
        for code in seat_codes:
            if code not in self._valid:
                raise SeatUnavailableError(f"Unknown seat code: {code!r}")
            if code in self._reserved:
                raise SeatUnavailableError(f"Seat {code!r} already reserved.")
        return tuple(seat_codes)

    def commit_reservation(self, seat_codes: tuple[str, ...]) -> None:
        self.validate_batch(list(seat_codes))
        self._reserved.update(seat_codes)


def main() -> None:
    seat_map = SeatMap({"A1", "A2", "A3", "B1", "B2"})
    checked = seat_map.validate_batch(["A1", "A2"])
    seat_map.commit_reservation(checked)
    print(
        f"Reserved {checked} | "
        f"{seat_map.reserved_count}/{seat_map.capacity} taken"
    )


if __name__ == "__main__":
    main()
