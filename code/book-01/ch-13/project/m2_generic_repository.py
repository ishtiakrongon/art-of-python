"""Guided Project — Milestone 2: PEP 695 InMemoryRepository[T: HasId]."""

from dataclasses import dataclass
from typing import Protocol

type EntityId = str


class HasId(Protocol):
    @property
    def id(self) -> EntityId: ...


class RepositoryError(Exception):
    pass


class DuplicateEntityError(RepositoryError):
    pass


class EntityNotFoundError(RepositoryError):
    pass


class InMemoryRepository[T: HasId]:
    """Type-safe generic in-memory repository keyed by entity.id."""

    def __init__(self) -> None:
        self._items: dict[EntityId, T] = {}

    def add(self, entity: T) -> None:
        if entity.id in self._items:
            raise DuplicateEntityError(
                f"Entity with id {entity.id!r} already exists."
            )
        self._items[entity.id] = entity

    def get(self, entity_id: EntityId) -> T:
        if entity_id not in self._items:
            raise EntityNotFoundError(
                f"Entity with id {entity_id!r} was not found."
            )
        return self._items[entity_id]

    def delete(self, entity_id: EntityId) -> T:
        if entity_id not in self._items:
            raise EntityNotFoundError(
                f"Entity with id {entity_id!r} was not found."
            )
        return self._items.pop(entity_id)

    def list_all(self) -> list[T]:
        return list(self._items.values())


@dataclass(frozen=True, slots=True)
class Room:
    id: EntityId
    floor: int
    room_type: str


def main() -> None:
    rooms = InMemoryRepository[Room]()
    rooms.add(Room("R-101", 1, "Standard"))
    rooms.add(Room("R-301", 3, "Deluxe"))
    print("Fetched:", rooms.get("R-301"))
    print("All rooms:", len(rooms.list_all()))


if __name__ == "__main__":
    main()
