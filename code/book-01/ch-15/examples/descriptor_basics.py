"""The Descriptor Protocol (__get__, __set__, __set_name__) & binding."""

from typing import overload


class PositiveIntField:
    """Data descriptor enforcing strictly positive integers per instance."""

    def __set_name__(self, owner: type, name: str) -> None:
        self._storage_name = f"_{name}"

    @overload
    def __get__(self, instance: None, owner: type) -> PositiveIntField: ...

    @overload
    def __get__(self, instance: object, owner: type) -> int: ...

    def __get__(
        self, instance: object | None, owner: type
    ) -> PositiveIntField | int:
        if instance is None:
            return self
        return getattr(instance, self._storage_name)

    def __set__(self, instance: object, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"Expected int, got {type(value).__name__}")
        if value <= 0:
            raise ValueError("Value must be positive.")
        setattr(instance, self._storage_name, value)


class Room:
    capacity = PositiveIntField()

    def __init__(self, number: str, capacity: int) -> None:
        self.number = number
        self.capacity = capacity

    def label(self) -> str:
        return f"Room {self.number} (cap {self.capacity})"


if __name__ == "__main__":
    r = Room("301", 2)
    print(r.label())
    # Even methods are Non-Data Descriptors: calling __get__ binds `self`!
    bound_method = Room.label.__get__(r, Room)
    print("Manual __get__ bound method:", bound_method())
