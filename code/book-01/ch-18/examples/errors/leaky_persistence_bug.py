"""Debugging Lab: Leaky persistence coupling & mutate-before-validate bug."""

from __future__ import annotations

import json
from pathlib import Path


class LeakyRoomTask:
    """ANTI-PATTERN: Mixes JSON I/O into domain entity & mutates too early."""

    def __init__(self, room_number: str, store_path: Path) -> None:
        self.room_number = room_number
        self.status = "DIRTY"
        self.assigned_to: str | None = None
        self.store_path = store_path

    def assign(self, staff_name: str) -> None:
        # BUG 1: Mutates assigned_to BEFORE checking if transition is legal!
        self.assigned_to = staff_name
        if self.status != "DIRTY":
            raise ValueError(f"Cannot assign room in status {self.status!r}.")
        self.status = "ASSIGNED"

        # BUG 2: Domain entity directly reads/writes raw JSON with no wrapper!
        raw = json.loads(self.store_path.read_text(encoding="utf-8"))
        raw[self.room_number] = {
            "status": self.status,
            "assigned_to": self.assigned_to,
        }
        self.store_path.write_text(json.dumps(raw), encoding="utf-8")


def trigger_mutate_before_validate_bug(store_path: Path) -> None:
    """Shows how failed assign() corrupts assigned_to on an already-CLEAN task."""
    task = LeakyRoomTask("501", store_path)
    task.status = "CLEAN"
    task.assigned_to = "Hana Sato"

    try:
        task.assign("Kenji Mori")  # Should fail AND leave Hana Sato intact!
    except ValueError:
        pass

    if task.assigned_to != "Hana Sato":
        raise AssertionError(
            "State corrupted by failed transition! "
            f"Expected 'Hana Sato', got {task.assigned_to!r}"
        )


def trigger_leaky_json_bug(corrupt_file: Path) -> None:
    """Shows raw json.JSONDecodeError leaking straight out of domain assign()."""
    corrupt_file.write_text("{corrupt json!!!", encoding="utf-8")
    task = LeakyRoomTask("302", corrupt_file)
    task.assign("Kenji Mori")


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        trigger_mutate_before_validate_bug(Path(tmp) / "store.json")
