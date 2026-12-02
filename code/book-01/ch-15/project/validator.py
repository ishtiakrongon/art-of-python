"""Guided Project — Complete Reference: Mini Declarative Validation Framework.

Demonstrates the exact descriptor + __init_subclass__ + __slots__ machinery
that powers libraries like Pydantic and SQLAlchemy:
- `NonEmptyString` and `BoundedInt` typed data descriptors via `__set_name__`.
- `ValidatedModel` base using `__init_subclass__` (no metaclass!) to discover
  declared validated fields and provide automatic `__repr__` and `to_dict()`.
- Both standard (`RoomBooking`) and compact slotted (`SlottedRoomBooking`)
  declarative models sharing the exact same descriptor classes.
"""

import sys
from typing import overload


class NonEmptyString:
    """Data descriptor validating and stripping non-empty strings."""

    def __init__(self, *, max_length: int = 80) -> None:
        if max_length <= 0:
            raise ValueError("max_length must be positive.")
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
    """Data descriptor enforcing inclusive integer range bounds."""

    def __init__(self, *, min_value: int, max_value: int) -> None:
        if min_value > max_value:
            raise ValueError("min_value must not exceed max_value.")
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


class ValidatedModel:
    """Base discovering descriptor fields cleanly via __init_subclass__."""

    __slots__ = ()
    _validated_fields: tuple[str, ...] = ()

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        discovered: list[str] = []
        for base in reversed(cls.__mro__):
            for attr_name, attr_val in base.__dict__.items():
                if isinstance(attr_val, (NonEmptyString, BoundedInt)) and (
                    attr_name not in discovered
                ):
                    discovered.append(attr_name)
        cls._validated_fields = tuple(discovered)

    def to_dict(self) -> dict[str, object]:
        return {name: getattr(self, name) for name in self._validated_fields}

    def __repr__(self) -> str:
        pairs = ", ".join(
            f"{name}={getattr(self, name)!r}"
            for name in self._validated_fields
        )
        return f"{type(self).__name__}({pairs})"


class RoomBooking(ValidatedModel):
    """Standard declarative model using a per-instance __dict__."""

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


class SlottedRoomBooking(ValidatedModel):
    """Compact __slots__ model sharing the exact same descriptors."""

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
    std = RoomBooking("  Hana Sato  ", "R-301", 3, 2)
    slt = SlottedRoomBooking("Kenji Mori", "R-204", 5, 1)

    std_size = sys.getsizeof(std) + sys.getsizeof(std.__dict__)
    slt_size = sys.getsizeof(slt)

    print("DECLARATIVE VALIDATION DEMO")
    print("-" * 52)
    print("Standard:", std)
    print("Slotted: ", slt)
    print("Fields:  ", RoomBooking._validated_fields)
    print("As dict: ", slt.to_dict())
    print(f"Memory:   standard={std_size}B vs slotted={slt_size}B")


if __name__ == "__main__":
    main()
