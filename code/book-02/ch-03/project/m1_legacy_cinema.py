"""Milestone 1: Legacy CinemaManager baseline before refactoring."""


class LegacyCinemaManager:
    """Monolithic baseline captured before applying GRASP & SOLID."""

    def __init__(self) -> None:
        self._seats: dict[str, list[str]] = {}
        self._reserved: dict[str, list[str]] = {}
        self._prices: dict[str, int] = {}

    def register_screening(
        self, screening_id: str, seats: list[str], base_price_yen: int
    ) -> None:
        self._seats[screening_id] = list(seats)
        self._reserved[screening_id] = []
        self._prices[screening_id] = base_price_yen

    def book_seats(
        self,
        screening_id: str,
        requested: list[str],
        is_matinee: bool = False,
    ) -> int:
        all_seats = self._seats[screening_id]
        taken = self._reserved[screening_id]
        for seat in requested:
            if seat not in all_seats or seat in taken:
                raise ValueError(f"Seat {seat!r} unavailable.")
        unit = self._prices[screening_id] - (400 if is_matinee else 0)
        taken.extend(requested)
        return unit * len(requested)

    def remaining_count(self, screening_id: str) -> int:
        return len(self._seats[screening_id]) - len(
            self._reserved[screening_id]
        )


def main() -> None:
    mgr = LegacyCinemaManager()
    mgr.register_screening("SC-101", ["A1", "A2", "A3", "B1", "B2"], 1800)
    total = mgr.book_seats("SC-101", ["A1", "A2"], is_matinee=True)
    left = mgr.remaining_count("SC-101")
    print(f"Booked 2 matinee seats: ¥{total:,} | left={left}")


if __name__ == "__main__":
    main()
