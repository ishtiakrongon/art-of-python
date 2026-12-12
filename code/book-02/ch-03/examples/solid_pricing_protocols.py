"""SOLID OCP & DIP in Python: narrow Protocol vs plain callable."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


class TicketPricing(Protocol):
    """Narrow ISP/DIP contract: compute total yen for seat_count tickets."""

    def quote_total_yen(
        self, base_price_yen: int, seat_count: int
    ) -> int: ...


@dataclass(frozen=True, slots=True)
class StandardPricing:
    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        return base_price_yen * seat_count


@dataclass(frozen=True, slots=True)
class StudentDiscountPricing:
    discount_per_seat_yen: int = 500

    def quote_total_yen(self, base_price_yen: int, seat_count: int) -> int:
        unit = max(0, base_price_yen - self.discount_per_seat_yen)
        return unit * seat_count


# Pythonic alternative when pricing needs zero state: a plain callable!
type PricingFn = Callable[[int, int], int]


def vip_surcharge_pricing(base_price_yen: int, seat_count: int) -> int:
    return (base_price_yen + 600) * seat_count


def format_quote(
    base_price_yen: int, seat_count: int, policy: TicketPricing
) -> str:
    total = policy.quote_total_yen(base_price_yen, seat_count)
    return f"{seat_count} seat(s) -> ¥{total:,}"


def main() -> None:
    print("Standard:", format_quote(1800, 2, StandardPricing()))
    print("Student: ", format_quote(1800, 2, StudentDiscountPricing(500)))
    fn: PricingFn = vip_surcharge_pricing
    print(f"VIP fn:  2 seat(s) -> ¥{fn(1800, 2):,}")


if __name__ == "__main__":
    main()
