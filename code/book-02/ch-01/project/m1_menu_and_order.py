"""Milestone 1: Immutable menu items, order lines, and order totals."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MenuItem:
    code: str
    name: str
    price_yen: int
    available: bool = True

    def __post_init__(self) -> None:
        if not self.code.strip():
            raise ValueError("Menu item code must not be blank.")
        if not self.name.strip():
            raise ValueError("Menu item name must not be blank.")
        if self.price_yen <= 0:
            raise ValueError("price_yen must be positive.")


@dataclass(frozen=True, slots=True)
class OrderLine:
    item: MenuItem
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("Order line quantity must be at least 1.")

    @property
    def subtotal_yen(self) -> int:
        return self.item.price_yen * self.quantity


@dataclass(frozen=True, slots=True)
class RoomOrder:
    order_id: str
    room_number: str
    lines: tuple[OrderLine, ...]

    def __post_init__(self) -> None:
        if not self.lines:
            raise ValueError("RoomOrder must contain at least one line.")

    @property
    def subtotal_yen(self) -> int:
        return sum(line.subtotal_yen for line in self.lines)


def main() -> None:
    ramen = MenuItem("RMN", "Yuzu Shio Ramen", 1600)
    tea = MenuItem("MTC", "Iced Matcha", 650)
    order = RoomOrder(
        order_id="RS-0001",
        room_number="402",
        lines=(OrderLine(ramen, 1), OrderLine(tea, 2)),
    )
    print(
        f"{order.order_id} (Room {order.room_number}): "
        f"¥{order.subtotal_yen:,}"
    )


if __name__ == "__main__":
    main()
