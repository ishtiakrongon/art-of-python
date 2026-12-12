"""Milestone 3: Open-Closed TicketPricing Protocol & DIP policies."""

from dataclasses import dataclass
from typing import Protocol


class TicketPricing(Protocol):
    """Consumer-owned pricing contract (ISP + DIP + Protected Variations)."""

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


def main() -> None:
    policies: list[tuple[str, TicketPricing]] = [
        ("Standard", StandardPricing()),
        ("Matinee ", MatineePricing(400)),
        ("VIP     ", VipPricing(600)),
    ]
    for label, policy in policies:
        total = policy.quote_total_yen(1800, 2)
        print(f"{label}: 2 tickets -> ¥{total:,}")


if __name__ == "__main__":
    main()
