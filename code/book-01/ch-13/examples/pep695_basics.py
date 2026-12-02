"""Modern Python 3.12+ PEP 695 generics, type aliases, and upper bounds."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

type EntityId = str


class HasId(Protocol):
    @property
    def id(self) -> EntityId: ...


def first[T](items: Sequence[T]) -> T:
    """Return the first element of any non-empty sequence, preserving T."""
    if not items:
        raise ValueError("Cannot take first() of an empty sequence.")
    return items[0]


def index_by_id[T: HasId](items: Sequence[T]) -> dict[EntityId, T]:
    """Build an ID lookup map for any entity satisfying HasId."""
    return {item.id: item for item in items}


@dataclass(frozen=True, slots=True)
class Room:
    id: EntityId
    floor: int


if __name__ == "__main__":
    rooms = [Room("R-101", 1), Room("R-205", 2)]
    lead_room = first(rooms)  # Statically inferred as Room!
    by_id = index_by_id(rooms)  # Statically inferred as dict[EntityId, Room]!
    print("First room:", lead_room)
    print("Lookup R-205:", by_id["R-205"])
