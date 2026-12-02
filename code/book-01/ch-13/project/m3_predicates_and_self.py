"""Guided Project — Milestone 3: Predicates, Fluent Self & @overload."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal, Protocol, Self, overload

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
    def __init__(self) -> None:
        self._items: dict[EntityId, T] = {}

    def add(self, entity: T) -> None:
        if entity.id in self._items:
            raise DuplicateEntityError(f"Duplicate id: {entity.id!r}")
        self._items[entity.id] = entity

    def add_many(self, entities: Iterable[T]) -> Self:
        for entity in entities:
            self.add(entity)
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
            raise EntityNotFoundError(f"Missing id: {entity_id!r}")
        return None

    def find_where(self, predicate: Callable[[T], bool]) -> list[T]:
        return [item for item in self._items.values() if predicate(item)]

    def list_all(self) -> list[T]:
        return list(self._items.values())


@dataclass(frozen=True, slots=True)
class Room:
    id: EntityId
    floor: int
    clean: bool = True


def main() -> None:
    repo = InMemoryRepository[Room]().add_many(
        [
            Room("R-101", 1, clean=False),
            Room("R-201", 2, clean=True),
            Room("R-202", 2, clean=False),
        ]
    )
    dirty = repo.find_where(lambda r: not r.clean)
    print("Dirty rooms:", [r.id for r in dirty])
    print("Optional missing:", repo.get("R-999", strict=False))


if __name__ == "__main__":
    main()
