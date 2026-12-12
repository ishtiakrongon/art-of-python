"""Complete Reference: Hotel Room Service Ordering Specification."""

from dataclasses import dataclass
from enum import StrEnum


class RoomServiceError(Exception):
    """Base exception for all room service use-case rule violations."""


class InvalidRoomError(RoomServiceError):
    """Raised when the requested room is not currently occupied."""


class QuietHoursError(RoomServiceError):
    """Raised when an order arrives outside kitchen hours (06:00-22:59)."""


class ItemUnavailableError(RoomServiceError):
    """Raised when an item code is unknown or marked sold out."""


class MinimumOrderError(RoomServiceError):
    """Raised when the order subtotal falls below the delivery minimum."""


class OrderNotFoundError(RoomServiceError):
    """Raised when looking up or cancelling an unknown order ID."""


class OrderStatus(StrEnum):
    ACCEPTED = "accepted"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class MenuItem:
    code: str
    name: str
    price_yen: int
    available: bool = True

    def __post_init__(self) -> None:
        if not self.code.strip() or not self.name.strip():
            raise ValueError("Menu item code and name must not be blank.")
        if self.price_yen <= 0:
            raise ValueError("price_yen must be strictly positive.")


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
    status: OrderStatus = OrderStatus.ACCEPTED

    def __post_init__(self) -> None:
        if not self.lines:
            raise ValueError("RoomOrder must contain at least one line.")
        if self.delivery_fee_yen < 0:
            raise ValueError("delivery_fee_yen must be non-negative.")

    @property
    def subtotal_yen(self) -> int:
        return sum(line.subtotal_yen for line in self.lines)

    @property
    def total_yen(self) -> int:
        return self.subtotal_yen + self.delivery_fee_yen


class RoomServiceUseCase:
    """Executable spec for Place & Cancel Room Service use cases."""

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
        self._orders: dict[str, RoomOrder] = {}
        self._next_seq = 1

    def place_order(
        self,
        room_number: str,
        requested_items: list[tuple[str, int]],
        hour_24: int,
    ) -> RoomOrder:
        # 1. Validate all preconditions before mutating internal state
        if not 0 <= hour_24 <= 23:
            raise ValueError("hour_24 must be between 0 and 23.")
        if hour_24 < self.OPEN_HOUR or hour_24 >= self.CLOSE_HOUR:
            raise QuietHoursError(
                f"Kitchen closed at {hour_24:02d}:00 (open 06:00-22:59)."
            )
        if room_number not in self._occupied_rooms:
            raise InvalidRoomError(
                f"Room {room_number!r} is not an active occupied room."
            )
        if not requested_items:
            raise ValueError("Order must request at least one item.")

        merged: dict[str, int] = {}
        for code, qty in requested_items:
            if qty <= 0:
                raise ValueError(
                    f"Quantity for {code!r} must be at least 1, got {qty}."
                )
            item = self._menu.get(code)
            if item is None or not item.available:
                raise ItemUnavailableError(
                    f"Menu item {code!r} is unavailable."
                )
            merged[code] = merged.get(code, 0) + qty

        lines = tuple(
            OrderLine(item=self._menu[code], quantity=qty)
            for code, qty in merged.items()
        )
        subtotal = sum(line.subtotal_yen for line in lines)
        if subtotal < self.MINIMUM_SUBTOTAL_YEN:
            raise MinimumOrderError(
                f"Subtotal ¥{subtotal:,} is below minimum "
                f"¥{self.MINIMUM_SUBTOTAL_YEN:,}."
            )

        # 2. Compute derived fields and record accepted order
        fee = (
            0
            if subtotal >= self.FREE_DELIVERY_THRESHOLD_YEN
            else self.STANDARD_DELIVERY_FEE_YEN
        )
        order_id = f"RS-{self._next_seq:04d}"
        self._next_seq += 1
        order = RoomOrder(
            order_id=order_id,
            room_number=room_number,
            lines=lines,
            delivery_fee_yen=fee,
        )
        self._orders[order_id] = order
        return order

    def cancel_order(self, order_id: str) -> RoomOrder:
        existing = self._orders.get(order_id)
        if existing is None:
            raise OrderNotFoundError(f"Unknown order ID: {order_id!r}")
        if existing.status is OrderStatus.CANCELLED:
            return existing
        cancelled = RoomOrder(
            order_id=existing.order_id,
            room_number=existing.room_number,
            lines=existing.lines,
            delivery_fee_yen=existing.delivery_fee_yen,
            status=OrderStatus.CANCELLED,
        )
        self._orders[order_id] = cancelled
        return cancelled

    def active_orders_for_room(self, room_number: str) -> list[RoomOrder]:
        return [
            order
            for order in self._orders.values()
            if order.room_number == room_number
            and order.status is OrderStatus.ACCEPTED
        ]


def render_order_receipt(order: RoomOrder) -> str:
    header = (
        f"ROOM SERVICE RECEIPT {order.order_id} "
        f"(Room {order.room_number} | {order.status.upper()})"
    )
    rows = [header, "-" * 54]
    for line in order.lines:
        rows.append(
            f"{line.item.name:<26} x{line.quantity:<2}  "
            f"¥{line.subtotal_yen:>7,}"
        )
    rows.append("-" * 54)
    rows.append(f"{'Subtotal':<32} ¥{order.subtotal_yen:>7,}")
    rows.append(f"{'Delivery fee':<32} ¥{order.delivery_fee_yen:>7,}")
    rows.append(f"{'TOTAL':<32} ¥{order.total_yen:>7,}")
    return "\n".join(rows)


def main() -> None:
    menu = {
        "RMN": MenuItem("RMN", "Yuzu Shio Ramen", 1600),
        "MTC": MenuItem("MTC", "Iced Matcha", 650),
        "GYZ": MenuItem("GYZ", "Crispy Gyoza (6pc)", 850),
        "SHT": MenuItem("SHT", "Matcha Shortcake", 900, available=False),
    }
    service = RoomServiceUseCase(menu=menu, occupied_rooms={"402", "510"})

    order_one = service.place_order(
        "402", [("RMN", 1), ("MTC", 2)], hour_24=20
    )
    print(render_order_receipt(order_one))
    print()

    order_two = service.place_order(
        "510", [("RMN", 2), ("GYZ", 1)], hour_24=21
    )
    print(render_order_receipt(order_two))


if __name__ == "__main__":
    main()
