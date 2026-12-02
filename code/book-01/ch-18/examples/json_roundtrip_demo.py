"""Safe JSON persistence boundary with pathlib.Path and error wrapping."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path


class PersistenceError(Exception):
    """Domain-safe storage exception shielding callers from raw I/O errors."""


def save_records(path: Path, records: list[dict[str, object]]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(records, indent=2) + "\n", encoding="utf-8"
        )
    except OSError as exc:
        raise PersistenceError(f"Could not write {path}: {exc}") from exc


def load_records(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PersistenceError(f"Could not load {path}: {exc}") from exc
    if not isinstance(data, list):
        raise PersistenceError("Expected a JSON list of room records.")
    return data


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "tasks.json"
        save_records(
            store,
            [{"room_number": "302", "priority": 1, "status": "DIRTY"}],
        )
        loaded = load_records(store)
        print("Loaded from JSON:", loaded)


if __name__ == "__main__":
    main()
