"""Complete Reference: Cinema Seat Reservation (GRASP & SOLID)."""

from dataclasses import dataclass
from typing import Protocol


class ReservationError(Exception):
    """Base error for cinema seat reservation failures."""


class SeatUnavailableError(ReservationError):
    """Raised when a seat is unknown, duplicated, or already taken."""


class ScreeningNotFoundError(ReservationError):
    """Raised when referencing an unregistered screening ID."""


class InvalidPricingError(ReservationError):
    """Raised when a pricing policy violates the non-negative LSP contract."""


class TicketPricing(Protocol):
    """Narrow pricing Protocol shielding controller from policy churn."""

    def quote_total_yen(
        self, base_price_yen: int, seat_count: int
    ) -> int: ...


@dataclass(frozen=True, slots=True)
class StandardPricing:
    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        return base_price_yen * seat_count


@dataclass(frozen=True, slots=True)
class MatineePricing:
    discount_yen: int = 400

    def __post_init__(self) -> None:
        if self.discount_yen < 0:
            raise ValueError("discount_yen must be non-negative.")

    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        unit = max(0, base_price_yen - self.discount_yen)
        return unit * seat_count


@dataclass(frozen=True, slots=True)
class VipPricing:
    surcharge_yen: int = 600

    def __post_init__(self) -> None:
        if self.surcharge_yen < 0:
            raise ValueError("surcharge_yen must be non-negative.")

    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        return (base_price_yen + self.surcharge_yen) * seat_count


class SeatMap:
    """Information Expert for O(1) seat checks and capacity invariants."""

    def __init__(self, seat_codes: set[str]) -> None:
        if not seat_codes:
            raise ValueError("SeatMap must define at least one seat.")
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

    def available_seats(self) -> list[str]:
        return sorted(self._valid - self._reserved)

    def validate_batch(self, seat_codes: list[str]) -> tuple[str, ...]:
        if not seat_codes:
            raise ValueError("Must request at least one seat.")
        if len(set(seat_codes)) != len(seat_codes):
            raise SeatUnavailableError("Duplicate seat codes in request.")
        for code in seat_codes:
            if code not in self._valid:
                raise SeatUnavailableError(f"Unknown seat code: {code!r}")
            if code in self._reserved:
                raise SeatUnavailableError(f"Seat {code!r} already reserved.")
        return tuple(seat_codes)

    def commit(self, seat_codes: tuple[str, ...]) -> None:
        self.validate_batch(list(seat_codes))
        self._reserved.update(seat_codes)


@dataclass(frozen=True, slots=True)
class Booking:
    booking_id: str
    screening_id: str
    customer_name: str
    seats: tuple[str, ...]
    total_yen: int


class Screening:
    """Cohesive Entity binding a movie schedule to its SeatMap."""

    def __init__(
        self,
        screening_id: str,
        movie_title: str,
        base_price_yen: int,
        seat_map: SeatMap,
    ) -> None:
        if not screening_id.strip() or not movie_title.strip():
            raise ValueError("screening_id and movie_title are required.")
        if base_price_yen <= 0:
            raise ValueError("base_price_yen must be positive.")
        self.screening_id = screening_id.strip()
        self.movie_title = movie_title.strip()
        self.base_price_yen = base_price_yen
        self.seat_map = seat_map


class ReservationController:
    """Thin GRASP Controller coordinating validation, pricing, and commit."""

    def __init__(self) -> None:
        self._screenings: dict[str, Screening] = {}
        self._bookings: list[Booking] = []
        self._next_seq = 1

    def register_screening(self, screening: Screening) -> None:
        self._screenings[screening.screening_id] = screening

    def reserve(
        self,
        screening_id: str,
        customer_name: str,
        seat_codes: list[str],
        pricing: TicketPricing,
    ) -> Booking:
        if not customer_name.strip():
            raise ValueError("customer_name must not be blank.")
        screening = self._screenings.get(screening_id)
        if screening is None:
            raise ScreeningNotFoundError(
                f"Unknown screening ID: {screening_id!r}"
            )

        # Validate seats AND compute pricing BEFORE mutating SeatMap!
        validated_seats = screening.seat_map.validate_batch(seat_codes)
        total_yen = pricing.quote_total_yen(
            screening.base_price_yen, len(validated_seats)
        )
        if total_yen < 0:
            raise InvalidPricingError(
                f"Pricing policy violated LSP with total_yen={total_yen}."
            )

        screening.seat_map.commit(validated_seats)
        booking = Booking(
            booking_id=f"BK-{self._next_seq:04d}",
            screening_id=screening.screening_id,
            customer_name=customer_name.strip(),
            seats=validated_seats,
            total_yen=total_yen,
        )
        self._next_seq += 1
        self._bookings.append(booking)
        return booking

    def bookings(self) -> tuple[Booking, ...]:
        return tuple(self._bookings)


def render_seat_summary(screening: Screening) -> str:
    sm = screening.seat_map
    avail = ", ".join(sm.available_seats()) or "SOLD OUT"
    return (
        f"{screening.screening_id} | {screening.movie_title} | "
        f"{sm.reserved_count}/{sm.capacity} booked | Free: {avail}"
    )


def main() -> None:
    controller = ReservationController()
    sc = Screening(
        screening_id="SC-101",
        movie_title="Tokyo Driftwood",
        base_price_yen=1800,
        seat_map=SeatMap({"A1", "A2", "A3", "B1", "B2"}),
    )
    controller.register_screening(sc)

    b1 = controller.reserve(
        "SC-101", "Hana Sato", ["A1", "A2"], MatineePricing()
    )
    b2 = controller.reserve("SC-101", "Kenji Mori", ["B1"], VipPricing())
    print(
        f"{b1.booking_id}: {b1.customer_name} {b1.seats} -> ¥{b1.total_yen:,}"
    )
    print(
        f"{b2.booking_id}: {b2.customer_name} {b2.seats} -> ¥{b2.total_yen:,}"
    )
    print(render_seat_summary(sc))


if __name__ == "__main__":
    main()
