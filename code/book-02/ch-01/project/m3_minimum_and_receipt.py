"""Milestone 3: Adding minimum-order invariant, delivery fee, and receipt."""

from dataclasses import dataclass


class RoomServiceError(Exception):
    """Base exception for room service use-case rejections."""


class InvalidRoomError(RoomServiceError):
    """Raised when the requested room is not currently occupied."""


class QuietHoursError(RoomServiceError):
    """Raised when the kitchen is closed for quiet hours."""


class ItemUnavailableError(RoomServiceError):
    """Raised when a menu item code is unknown or sold out."""


class MinimumOrderError(RoomServiceError):
    """Raised when the subtotal is below the minimum delivery threshold."""


@dataclass(frozen=True, slots=True)
class MenuItem:
    code: str
    name: str
    price_yen: int
    available: bool = True

    def __post_init__(self) -> None:
        if not self.code.strip() or not self.name.strip():
            raise ValueError("Menu item code and name are required.")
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
    delivery_fee_yen: int

    @property
    def subtotal_yen(self) -> int:
        return sum(line.subtotal_yen for line in self.lines)

    @property
    def total_yen(self) -> int:
        return self.subtotal_yen + self.delivery_fee_yen


class RoomServiceUseCase:
    OPEN_HOUR = 6
    CLOSE_HOUR = 23
    MINIMUM_SUBTOTAL_YEN = 1200
    FREE_DELIVERY_THRESHOLD_YEN = 3000
    STANDARD_DELIVERY_FEE_YEN = 300

    def __init__(
        self,
        menu: dict[str, MenuItem],
        occupied_rooms: set[str],
    ) -> None:
        self._menu = dict(menu)
        self._occupied_rooms = set(occupied_rooms)
        self._next_seq = 1

    def place_order(
        self,
        room_number: str,
        requested_items: list[tuple[str, int]],
        hour_24: int,
    ) -> RoomOrder:
        if not 0 <= hour_24 <= 23:
            raise ValueError("hour_24 must be between 0 and 23.")
        if hour_24 < self.OPEN_HOUR or hour_24 >= self.CLOSE_HOUR:
            raise QuietHoursError(
                f"Kitchen closed at {hour_24:02d}:00 (06:00-22:59 only)."
            )
        if room_number not in self._occupied_rooms:
            raise InvalidRoomError(
                f"Room {room_number!r} is not an active occupied room."
            )
        if not requested_items:
            raise ValueError("Order must request at least one item.")

        lines: list[OrderLine] = []
        for code, qty in requested_items:
            item = self._menu.get(code)
            if item is None or not item.available:
                raise ItemUnavailableError(
                    f"Menu item {code!r} is unavailable."
                )
            lines.append(OrderLine(item=item, quantity=qty))

        subtotal = sum(line.subtotal_yen for line in lines)
        if subtotal < self.MINIMUM_SUBTOTAL_YEN:
            raise MinimumOrderError(
                f"Subtotal ¥{subtotal:,} is below minimum "
                f"¥{self.MINIMUM_SUBTOTAL_YEN:,}."
            )

        fee = (
            0
            if subtotal >= self.FREE_DELIVERY_THRESHOLD_YEN
            else self.STANDARD_DELIVERY_FEE_YEN
        )
        order_id = f"RS-{self._next_seq:04d}"
        self._next_seq += 1
        return RoomOrder(
            order_id=order_id,
            room_number=room_number,
            lines=tuple(lines),
            delivery_fee_yen=fee,
        )


def render_order_receipt(order: RoomOrder) -> str:
    rows = [
        f"ROOM SERVICE RECEIPT {order.order_id} (Room {order.room_number})",
        "-" * 48,
    ]
    for line in order.lines:
        rows.append(
            f"{line.item.name:<24} x{line.quantity:<2}  "
            f"¥{line.subtotal_yen:>7,}"
        )
    rows.append("-" * 48)
    rows.append(f"{'Subtotal':<30} ¥{order.subtotal_yen:>7,}")
    rows.append(f"{'Delivery fee':<30} ¥{order.delivery_fee_yen:>7,}")
    rows.append(f"{'TOTAL':<30} ¥{order.total_yen:>7,}")
    return "\n".join(rows)


def main() -> None:
    menu = {
        "RMN": MenuItem("RMN", "Yuzu Shio Ramen", 1600),
        "MTC": MenuItem("MTC", "Iced Matcha", 650),
    }
    service = RoomServiceUseCase(menu=menu, occupied_rooms={"402"})
    order = service.place_order("402", [("RMN", 1), ("MTC", 2)], hour_24=20)
    print(render_order_receipt(order))


if __name__ == "__main__":
    main()
