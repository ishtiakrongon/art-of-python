"""Chapter 10 Example: Structural subtyping with typing.Protocol."""

from typing import Protocol


class KeyValueReader(Protocol):
    """Structural contract: ANY class with this .get() shape qualifies."""

    def get(self, key: str) -> str | None: ...


class MemoryCache:
    """Does NOT inherit from KeyValueReader — matches purely by shape!"""

    def __init__(self, initial: dict[str, str]) -> None:
        self._data = dict(initial)

    def get(self, key: str) -> str | None:
        return self._data.get(key)


class StaticLookup:
    """Another completely unrelated class matching KeyValueReader."""

    def get(self, key: str) -> str | None:
        return f"default-note-for-{key}"


def read_room_note(reader: KeyValueReader, room_id: str) -> str:
    note = reader.get(room_id)
    return note if note is not None else "(empty)"


def main() -> None:
    cache = MemoryCache({"201": "Late checkout 13:00"})
    fallback = StaticLookup()
    print("Cache:   ", read_room_note(cache, "201"))
    print("Missing: ", read_room_note(cache, "305"))
    print("Fallback:", read_room_note(fallback, "305"))


if __name__ == "__main__":
    main()
