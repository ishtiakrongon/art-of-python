"""Before GRASP/SOLID: A tangled CinemaManager 'God Controller'."""


class CinemaManager:
    """Does seat validation, pricing math, bookings, and rendering in one."""

    def __init__(self) -> None:
        self.screenings: dict[str, dict[str, object]] = {}
        self.bookings: list[dict[str, object]] = []

    def add_screening(
        self,
        screening_id: str,
        movie: str,
        seats: list[str],
        base_price_yen: int,
        is_matinee: bool = False,
    ) -> None:
        self.screenings[screening_id] = {
            "movie": movie,
            "all_seats": list(seats),
            "reserved": [],
            "base_price": base_price_yen,
            "is_matinee": is_matinee,
        }

    def book(
        self,
        screening_id: str,
        customer: str,
        requested_seats: list[str],
        tier: str = "standard",
    ) -> int:
        info = self.screenings[screening_id]
        all_seats = info["all_seats"]
        reserved = info["reserved"]
        assert isinstance(all_seats, list) and isinstance(reserved, list)
        # O(n) linear membership checks mixed into controller!
        for seat in requested_seats:
            if seat not in all_seats or seat in reserved:
                raise ValueError(f"Seat {seat!r} unavailable.")
        base = info["base_price"]
        assert isinstance(base, int)
        # Rigid if/elif pricing pyramid violates Open-Closed Principle
        if tier == "vip":
            unit_price = base + 600
        elif info["is_matinee"]:
            unit_price = base - 400
        else:
            unit_price = base
        total = unit_price * len(requested_seats)
        reserved.extend(requested_seats)
        self.bookings.append(
            {
                "screening_id": screening_id,
                "customer": customer,
                "seats": list(requested_seats),
                "total": total,
            }
        )
        return total


def main() -> None:
    mgr = CinemaManager()
    mgr.add_screening("SC-1", "Tokyo Driftwood", ["A1", "A2", "A3"], 1800)
    total = mgr.book("SC-1", "Hana Sato", ["A1", "A2"], tier="vip")
    print(f"Legacy booking total: ¥{total:,}")


if __name__ == "__main__":
    main()
