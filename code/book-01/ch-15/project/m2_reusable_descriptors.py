"""Guided Project — Milestone 2: Reusable NonEmptyString & BoundedInt."""

from typing import overload


class NonEmptyString:
    """Data descriptor validating and stripping non-empty strings."""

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
    """Data descriptor enforcing inclusive [min_value, max_value] ints."""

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


class RoomBooking:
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
    b1 = RoomBooking("  Hana Sato ", "R-301", 3, 2)
    b2 = RoomBooking("Kenji Mori", "R-204", 5, 1)
    print(f"b1: {b1.guest_name} ({b1.room_code}, {b1.nights}n)")
    print(f"b2: {b2.guest_name} ({b2.room_code}, {b2.nights}n)")


if __name__ == "__main__":
    main()
