"""Guided Project — Complete Reference: Pluggable Key-Value Storage Engine.

Demonstrates Dependency Inversion with typing.Protocol:
- `KeyValueStore` is a small structural Protocol owned by the domain.
- `InMemoryStore` and `JsonFileStore` satisfy `KeyValueStore` purely by shape
  (no inheritance required) and pass the exact same contract test suite.
- `NoteService` depends ONLY on `KeyValueStore`, remaining 100% decoupled
  from JSON files, disk paths, or future database backends.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class KeyValueStore(Protocol):
    """Minimal key-value storage contract."""

    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str) -> None: ...
    def delete(self, key: str) -> bool: ...
    def keys(self) -> list[str]: ...


class InMemoryStore:
    """In-memory adapter ideal for fast, deterministic unit tests."""

    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def set(self, key: str, value: str) -> None:
        if not key:
            raise ValueError("key must not be empty.")
        self._data[key] = value

    def delete(self, key: str) -> bool:
        if key not in self._data:
            return False
        del self._data[key]
        return True

    def keys(self) -> list[str]:
        return sorted(self._data.keys())


class JsonFileStore:
    """Disk-backed JSON adapter using safe pathlib.Path UTF-8 I/O."""

    def __init__(self, file_path: Path) -> None:
        self.file_path = Path(file_path)

    def _load(self) -> dict[str, str]:
        if not self.file_path.exists():
            return {}
        raw = json.loads(self.file_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("JSON storage file must contain a JSON object.")
        return {str(k): str(v) for k, v in raw.items()}

    def _save(self, data: dict[str, str]) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, indent=2, sort_keys=True)
        self.file_path.write_text(payload + "\n", encoding="utf-8")

    def get(self, key: str) -> str | None:
        return self._load().get(key)

    def set(self, key: str, value: str) -> None:
        if not key:
            raise ValueError("key must not be empty.")
        data = self._load()
        data[key] = value
        self._save(data)

    def delete(self, key: str) -> bool:
        data = self._load()
        if key not in data:
            return False
        del data[key]
        self._save(data)
        return True

    def keys(self) -> list[str]:
        return sorted(self._load().keys())


class NoteService:
    """Hotel shift-notes domain service decoupled via Dependency Inversion."""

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

    def list_noted_rooms(self) -> list[str]:
        return self._store.keys()

    def render_notes_board(self) -> str:
        rule = "-" * 56
        lines = ["HOTEL ROOM SHIFT NOTES", rule]
        room_ids = self.list_noted_rooms()
        if not room_ids:
            lines.append("(No active room notes)")
        else:
            for room_id in room_ids:
                note = self._store.get(room_id)
                lines.append(f"Room {room_id:<4} | {note}")
        lines.append(rule)
        lines.append(f"Active notes: {len(room_ids)}")
        return "\n".join(lines)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        json_path = Path(tmp_dir) / "shift_notes.json"
        for label, store in (
            ("IN-MEMORY ADAPTER", InMemoryStore()),
            ("JSON FILE ADAPTER", JsonFileStore(json_path)),
        ):
            service = NoteService(store)
            service.save_note("305", "VIP fruit basket at 15:00")
            service.save_note("201", "Extra feather pillows")
            print(f"=== {label} ===")
            print(service.render_notes_board())


if __name__ == "__main__":
    main()
