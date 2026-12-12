"""Intentional Bug: Mutating seats BEFORE pricing validation violates LSP/SRP."""


class BrokenPricingPolicy:
    """Violates LSP: raises unexpectedly or returns negative total."""

    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        if seat_count > 2:
            raise ValueError("Promo invalid for groups larger than 2.")
        return -500  # Violates non-negative price postcondition!


class BrokenReservationService:
    def __init__(self, seats: set[str]) -> None:
        self.valid_seats = frozenset(seats)
        self.reserved: set[str] = set()

    def reserve_seats(
        self, requested: list[str], pricing: BrokenPricingPolicy
    ) -> int:
        # BUG: Mutates self.reserved BEFORE pricing succeeds!
        self.reserved.update(requested)
        total = pricing.quote_total_yen(1800, len(requested))
        if total < 0:
            raise ValueError(f"Illegal negative total: {total}")
        return total


def trigger_bug() -> None:
    svc = BrokenReservationService({"A1", "A2", "A3"})
    policy = BrokenPricingPolicy()
    try:
        svc.reserve_seats(["A1", "A2", "A3"], policy)
    except ValueError:
        pass
    # Seats should STILL be free after the rejected booking, but they leaked!
    if svc.reserved:
        raise AssertionError(
            f"Ghost seats leaked after failed booking: {sorted(svc.reserved)}"
        )


if __name__ == "__main__":
    trigger_bug()
