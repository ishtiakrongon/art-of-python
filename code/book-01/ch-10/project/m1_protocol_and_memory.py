"""Guided Project — Milestone 1: KeyValueStore Protocol & InMemoryStore."""

from typing import Protocol


class KeyValueStore(Protocol):
    """Domain-owned storage seam — adapters need not inherit from this."""

    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str) -> None: ...
    def delete(self, key: str) -> bool: ...
    def keys(self) -> list[str]: ...


class InMemoryStore:
    """Fast, zero-I/O adapter backed by an in-memory dictionary."""

    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def set(self, key: str, value: str) -> None:
        self._data[key] = value

    def delete(self, key: str) -> bool:
        if key not in self._data:
            return False
        del self._data[key]
        return True

    def keys(self) -> list[str]:
        return sorted(self._data.keys())


class NoteService:
    """High-level domain service depending ONLY on the KeyValueStore seam."""

    def __init__(self, store: KeyValueStore) -> None:
        self._store = store

    def save_note(self, room_id: str, text: str) -> None:
        clean_id = room_id.strip()
        clean_text = text.strip()
        if not clean_id or not clean_text:
            raise ValueError("room_id and note text must not be empty.")
        self._store.set(clean_id, clean_text)

    def read_note(self, room_id: str) -> str | None:
        return self._store.get(room_id.strip())

    def clear_note(self, room_id: str) -> bool:
        return self._store.delete(room_id.strip())


def main() -> None:
    service = NoteService(InMemoryStore())
    service.save_note("201", "Extra feather pillows")
    print("Room 201:", service.read_note("201"))
    print("Cleared 201:", service.clear_note("201"))
    print("Room 201 after clear:", service.read_note("201"))


if __name__ == "__main__":
    main()
