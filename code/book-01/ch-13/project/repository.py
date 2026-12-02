"""Guided Project — Complete Reference: Typed Generic Repository Library.

Showcases modern Python 3.14 static typing in action:
- PEP 695 type alias (`type EntityId = str`) and generic class
  (`class InMemoryRepository[T: HasId]:`).
- Structural typing via `HasId(Protocol)`.
- Fluent chaining via `typing.Self`, precise return types via `@overload`.
- Structured summary dictionaries via `TypedDict`.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal, Protocol, Self, TypedDict, overload

type EntityId = str


class HasId(Protocol):
    """Structural contract for any entity stored in a repository."""

    @property
    def id(self) -> EntityId: ...


class RepositoryError(Exception):
    """Base domain exception for repository failures."""


class DuplicateEntityError(RepositoryError):
    """Raised when inserting an entity with an already-present ID."""


class EntityNotFoundError(RepositoryError):
    """Raised when an expected entity ID does not exist."""


class InMemoryRepository[T: HasId]:
    """Generic in-memory repository enforcing unique IDs in O(1) lookup."""

    def __init__(self) -> None:
        self._items: dict[EntityId, T] = {}

    def add(self, entity: T) -> None:
        if entity.id in self._items:
            raise DuplicateEntityError(
                f"Entity with id {entity.id!r} already exists."
            )
        self._items[entity.id] = entity

    def add_many(self, entities: Iterable[T]) -> Self:
        """Add all entities atomically (validate first) and return self."""
        batch = list(entities)
        seen: set[EntityId] = set()
        for entity in batch:
            if entity.id in self._items or entity.id in seen:
                raise DuplicateEntityError(
                    f"Entity with id {entity.id!r} already exists."
                )
            seen.add(entity.id)
        for entity in batch:
            self._items[entity.id] = entity
        return self

    @overload
    def get(
        self, entity_id: EntityId, *, strict: Literal[True] = True
    ) -> T: ...

    @overload
    def get(
        self, entity_id: EntityId, *, strict: Literal[False]
    ) -> T | None: ...

    def get(self, entity_id: EntityId, *, strict: bool = True) -> T | None:
        if entity_id in self._items:
            return self._items[entity_id]
        if strict:
            raise EntityNotFoundError(
                f"Entity with id {entity_id!r} was not found."
            )
        return None

    def delete(self, entity_id: EntityId) -> T:
        if entity_id not in self._items:
            raise EntityNotFoundError(
                f"Entity with id {entity_id!r} was not found."
            )
        return self._items.pop(entity_id)

    def list_all(self) -> list[T]:
        return list(self._items.values())

    def find_where(self, predicate: Callable[[T], bool]) -> list[T]:
        return [item for item in self._items.values() if predicate(item)]

    def count(self) -> int:
        return len(self._items)


@dataclass(frozen=True, slots=True)
class Room:
    id: EntityId
    floor: int
    room_type: str
    clean: bool = True


@dataclass(frozen=True, slots=True)
class Guest:
    id: EntityId
    full_name: str
    vip: bool = False


class HotelSnapshot(TypedDict):
    total_rooms: int
    dirty_room_ids: list[EntityId]
    vip_guest_names: list[str]


def build_snapshot(
    rooms: InMemoryRepository[Room],
    guests: InMemoryRepository[Guest],
) -> HotelSnapshot:
    dirty = rooms.find_where(lambda r: not r.clean)
    vips = guests.find_where(lambda g: g.vip)
    return {
        "total_rooms": rooms.count(),
        "dirty_room_ids": [room.id for room in dirty],
        "vip_guest_names": [guest.full_name for guest in vips],
    }


def main() -> None:
    room_repo = InMemoryRepository[Room]().add_many(
        [
            Room("R-101", 1, "Standard", clean=True),
            Room("R-204", 2, "Deluxe", clean=False),
            Room("R-305", 3, "Suite", clean=False),
        ]
    )
    guest_repo = InMemoryRepository[Guest]().add_many(
        [
            Guest("G-01", "Hana Sato", vip=True),
            Guest("G-02", "Kenji Mori", vip=False),
            Guest("G-03", "Yuki Tanaka", vip=True),
        ]
    )

    snapshot = build_snapshot(room_repo, guest_repo)
    print("HOTEL REPOSITORY SNAPSHOT")
    print("-" * 42)
    print(f"Total rooms:   {snapshot['total_rooms']}")
    print(f"Dirty rooms:   {', '.join(snapshot['dirty_room_ids'])}")
    print(f"VIP guests:    {', '.join(snapshot['vip_guest_names'])}")
    print(f"Lookup R-204:  {room_repo.get('R-204')}")
    print(f"Missing guest: {guest_repo.get('G-99', strict=False)}")


if __name__ == "__main__":
    main()
