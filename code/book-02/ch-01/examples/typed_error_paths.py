"""Explicit domain error hierarchy matching numbered use-case failures."""


class RoomServiceError(Exception):
    """Base error for all room service rule violations."""


class InvalidRoomError(RoomServiceError):
    """Raised when a room number is outside the active guest registry."""


class QuietHoursError(RoomServiceError):
    """Raised when ordering outside the kitchen's operating window."""


class ItemUnavailableError(RoomServiceError):
    """Raised when a requested menu item does not exist or is sold out."""


class MinimumOrderError(RoomServiceError):
    """Raised when an order subtotal falls below the delivery minimum."""


def validate_order_window(hour_24: int) -> None:
    if not 0 <= hour_24 <= 23:
        raise ValueError(f"hour_24 must be 0..23, got {hour_24}.")
    if hour_24 < 6 or hour_24 >= 23:
        raise QuietHoursError(
            f"Kitchen is closed at {hour_24:02d}:00 (open 06:00-22:59)."
        )


def main() -> None:
    for hour in (9, 23):
        try:
            validate_order_window(hour)
            print(f"{hour:02d}:00 -> Kitchen open")
        except QuietHoursError as exc:
            print(f"{hour:02d}:00 -> Rejected: {exc}")


if __name__ == "__main__":
    main()
