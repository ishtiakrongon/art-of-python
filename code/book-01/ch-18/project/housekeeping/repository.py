"""Repository layer: TaskRepository Protocol + In-Memory & JSON adapters."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from .domain import HousekeepingTask, PersistenceError


class TaskRepository(Protocol):
    """Storage boundary inverting dependencies away from concrete I/O."""

    def get(self, room_number: str) -> HousekeepingTask | None: ...

    def save(self, task: HousekeepingTask) -> None: ...

    def list_all(self) -> list[HousekeepingTask]: ...

    def delete(self, room_number: str) -> bool: ...


class InMemoryTaskRepository:
    """Fast, zero-I/O repository ideal for unit tests and ephemeral runs."""

    def __init__(self) -> None:
        self._store: dict[str, HousekeepingTask] = {}

    def get(self, room_number: str) -> HousekeepingTask | None:
        return self._store.get(room_number)

    def save(self, task: HousekeepingTask) -> None:
        self._store[task.room_number] = task

    def list_all(self) -> list[HousekeepingTask]:
        return list(self._store.values())

    def delete(self, room_number: str) -> bool:
        return self._store.pop(room_number, None) is not None


class JsonTaskRepository:
    """File-backed JSON repository using pathlib.Path and PersistenceError."""

    def __init__(self, path: Path) -> None:
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def _load_all(self) -> dict[str, HousekeepingTask]:
        if not self._path.exists():
            return {}
        try:
            raw_text = self._path.read_text(encoding="utf-8")
            payload = json.loads(raw_text)
        except (OSError, json.JSONDecodeError) as exc:
            raise PersistenceError(
                f"Failed to read task store {self._path}: {exc}"
            ) from exc

        if not isinstance(payload, list):
            raise PersistenceError(
                f"Corrupt task store {self._path}: expected a JSON list."
            )

        tasks: dict[str, HousekeepingTask] = {}
        for index, entry in enumerate(payload):
            if not isinstance(entry, dict):
                raise PersistenceError(
                    f"Corrupt entry at index {index} in {self._path}."
                )
            try:
                task = HousekeepingTask.from_record(entry)
            except ValueError as exc:
                raise PersistenceError(
                    f"Invalid task record at index {index}: {exc}"
                ) from exc
            tasks[task.room_number] = task
        return tasks

    def _write_all(self, tasks: dict[str, HousekeepingTask]) -> None:
        records = [tasks[room].to_record() for room in sorted(tasks.keys())]
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            serialized = json.dumps(records, indent=2) + "\n"
            self._path.write_text(serialized, encoding="utf-8")
        except OSError as exc:
            raise PersistenceError(
                f"Failed to write task store {self._path}: {exc}"
            ) from exc

    def get(self, room_number: str) -> HousekeepingTask | None:
        return self._load_all().get(room_number)

    def save(self, task: HousekeepingTask) -> None:
        tasks = self._load_all()
        tasks[task.room_number] = task
        self._write_all(tasks)

    def list_all(self) -> list[HousekeepingTask]:
        return list(self._load_all().values())

    def delete(self, room_number: str) -> bool:
        tasks = self._load_all()
        if room_number not in tasks:
            return False
        del tasks[room_number]
        self._write_all(tasks)
        return True
