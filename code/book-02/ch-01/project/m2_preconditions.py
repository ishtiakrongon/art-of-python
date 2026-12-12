"""Milestone 2: Enforcing use-case preconditions with domain exceptions."""

from dataclasses import dataclass


class RoomServiceError(Exception):
    """Base exception for room service use-case rejections."""


class InvalidRoomError(RoomServiceError):
    """Raised when the requested room is not currently occupied."""


class QuietHoursError(RoomServiceError):
    """Raised when the kitchen is closed for quiet hours."""


class ItemUnavailableError(RoomServiceError):
    """Raised when a menu item code is unknown or sold out."""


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

    @property
    def subtotal_yen(self) -> int:
        return sum(line.subtotal_yen for line in self.lines)


class RoomServiceUseCase:
    OPEN_HOUR = 6
    CLOSE_HOUR = 23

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

        order_id = f"RS-{self._next_seq:04d}"
        self._next_seq += 1
        return RoomOrder(
            order_id=order_id,
            room_number=room_number,
            lines=tuple(lines),
        )


def main() -> None:
    menu = {
        "RMN": MenuItem("RMN", "Yuzu Shio Ramen", 1600),
        "SHT": MenuItem("SHT", "Matcha Shortcake", 900, available=False),
    }
    service = RoomServiceUseCase(menu=menu, occupied_rooms={"402", "510"})
    order = service.place_order("402", [("RMN", 1)], hour_24=19)
    print(f"Accepted {order.order_id}: ¥{order.subtotal_yen:,}")


if __name__ == "__main__":
    main()
