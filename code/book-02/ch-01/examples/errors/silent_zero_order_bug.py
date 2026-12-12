"""Intentional Bug: Missing invariants allow zero-quantity and negative orders."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BrokenOrderLine:
    item_name: str
    unit_price: int
    quantity: int

    def line_total(self) -> int:
        return self.unit_price * self.quantity


def submit_broken_order(room: str, lines: list[BrokenOrderLine]) -> int:
    # BUG: Never checks that lines is non-empty, quantity > 0, or price > 0!
    return sum(line.line_total() for line in lines)


def trigger_bug() -> int:
    # A negative-price coupon line cancels out a ¥1,600 meal to ¥0!
    lines = [
        BrokenOrderLine("Tonkotsu Ramen", 1600, 1),
        BrokenOrderLine("Fake Discount", -1600, 1),
        BrokenOrderLine("Matcha Latte", 750, 0),
    ]
    total = submit_broken_order("402", lines)
    if total <= 0:
        raise AssertionError(
            f"Invariant violated: kitchen accepted ¥{total} order!"
        )
    return total


if __name__ == "__main__":
    trigger_bug()
