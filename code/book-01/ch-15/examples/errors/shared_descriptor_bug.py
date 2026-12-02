"""Debugging Lab (Intentional Bug): storing descriptor data on `self`!"""


class BrokenSharedName:
    """BUG: stores value on the descriptor itself (shared across ALL instances!)."""

    def __init__(self) -> None:
        self._value = ""

    def __get__(self, instance: object | None, owner: type) -> str:
        if instance is None:
            return ""
        return self._value

    def __set__(self, instance: object, value: str) -> None:
        if not value.strip():
            raise ValueError("Name cannot be blank.")
        # BUG: writes to `self._value` instead of `instance`!
        self._value = value.strip()


class BrokenBooking:
    guest_name = BrokenSharedName()

    def __init__(self, guest_name: str) -> None:
        self.guest_name = guest_name


def trigger_shared_descriptor_bug() -> tuple[str, str]:
    booking_a = BrokenBooking("Hana Sato")
    booking_b = BrokenBooking("Kenji Mori")
    # Creating booking_b silently clobbered booking_a.guest_name!
    return booking_a.guest_name, booking_b.guest_name
