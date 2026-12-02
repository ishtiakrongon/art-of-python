"""Guided Project — Milestone 1: HasId Protocol, Alias & Domain Errors."""

from dataclasses import dataclass
from typing import Protocol

type EntityId = str


class HasId(Protocol):
    """Any entity stored in our repository must expose a string `id`."""

    @property
    def id(self) -> EntityId: ...


class RepositoryError(Exception):
    """Base error for repository operations."""


class DuplicateEntityError(RepositoryError):
    """Raised when adding an entity whose ID already exists."""


class EntityNotFoundError(RepositoryError):
    """Raised when looking up or deleting a missing entity ID."""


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


def inspect_entity(entity: HasId) -> str:
    return f"{type(entity).__name__}(id={entity.id!r})"


def main() -> None:
    r = Room("R-301", 3, "Deluxe")
    g = Guest("G-104", "Hana Sato", vip=True)
    print(inspect_entity(r))
    print(inspect_entity(g))


if __name__ == "__main__":
    main()
