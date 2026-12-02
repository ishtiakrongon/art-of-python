"""Guided Project — Milestone 3: __slots__ Variant With Shared Descriptors."""

from typing import overload


class NonEmptyString:
    def __init__(self, *, max_length: int = 80) -> None:
        self._max_length = max_length
        self._public_name = ""
        self._storage_name = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self._public_name = name
        self._storage_name = f"_{name}"

    @overload
    def __get__(self, instance: None, owner: type) -> NonEmptyString: ...

    @overload
    def __get__(self, instance: object, owner: type) -> str: ...

    def __get__(
        self, instance: object | None, owner: type
    ) -> NonEmptyString | str:
        if instance is None:
            return self
        return getattr(instance, self._storage_name)

    def __set__(self, instance: object, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{self._public_name} must be a str.")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{self._public_name} must not be empty.")
        if len(cleaned) > self._max_length:
            raise ValueError(
                f"{self._public_name} exceeds {self._max_length} characters."
            )
        setattr(instance, self._storage_name, cleaned)


class BoundedInt:
    def __init__(self, *, min_value: int, max_value: int) -> None:
        self._min = min_value
        self._max = max_value
        self._public_name = ""
        self._storage_name = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self._public_name = name
        self._storage_name = f"_{name}"

    @overload
    def __get__(self, instance: None, owner: type) -> BoundedInt: ...

    @overload
    def __get__(self, instance: object, owner: type) -> int: ...

    def __get__(
        self, instance: object | None, owner: type
    ) -> BoundedInt | int:
        if instance is None:
            return self
        return getattr(instance, self._storage_name)

    def __set__(self, instance: object, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{self._public_name} must be an int.")
        if not (self._min <= value <= self._max):
            raise ValueError(
                f"{self._public_name} must be between "
                f"{self._min} and {self._max}."
            )
        setattr(instance, self._storage_name, value)


class SlottedRoomBooking:
    """Descriptors + __slots__: zero per-instance __dict__, typo-safe!"""

    __slots__ = ("_guest_name", "_room_code", "_nights", "_guests")

    guest_name = NonEmptyString(max_length=50)
    room_code = NonEmptyString(max_length=10)
    nights = BoundedInt(min_value=1, max_value=30)
    guests = BoundedInt(min_value=1, max_value=4)

    def __init__(
        self, guest_name: str, room_code: str, nights: int, guests: int
    ) -> None:
        self.guest_name = guest_name
        self.room_code = room_code
        self.nights = nights
        self.guests = guests


def main() -> None:
    s = SlottedRoomBooking("Hana Sato", "R-301", 4, 2)
    print("Slotted booking:", s.guest_name, s.room_code, s.nights)
    print("Has __dict__?", hasattr(s, "__dict__"))


if __name__ == "__main__":
    main()
