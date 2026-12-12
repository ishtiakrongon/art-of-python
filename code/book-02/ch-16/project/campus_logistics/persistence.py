"""Repository Protocols, Memory/JSON adapters, and atomic Unit of Work."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import TracebackType
from typing import Protocol

from .domain import BookCopy, DeliveryRequest, PersistenceError


class CatalogRepository(Protocol):
    """Domain-facing collection port for BookCopy persistence."""

    def get(self, copy_id: str) -> BookCopy | None: ...

    def save(self, copy_item: BookCopy) -> None: ...

    def list_all(self) -> list[BookCopy]: ...

    def delete(self, copy_id: str) -> bool: ...


class SnapshotCatalogRepository(CatalogRepository, Protocol):
    """Internal extension for adapters supporting UoW snapshot rollback."""

    def snapshot(self) -> list[dict[str, str | None]]: ...

    def restore(self, records: list[dict[str, str | None]]) -> None: ...


class InMemoryCatalogRepo:
    """Fast dictionary-backed CatalogRepository for tests and demos."""

    def __init__(self) -> None:
        self._copies: dict[str, BookCopy] = {}

    def get(self, copy_id: str) -> BookCopy | None:
        found = self._copies.get(copy_id)
        return copy.deepcopy(found) if found is not None else None

    def save(self, copy_item: BookCopy) -> None:
        self._copies[copy_item.copy_id] = copy.deepcopy(copy_item)

    def list_all(self) -> list[BookCopy]:
        return [copy.deepcopy(self._copies[k]) for k in sorted(self._copies)]

    def delete(self, copy_id: str) -> bool:
        return self._copies.pop(copy_id, None) is not None

    def snapshot(self) -> list[dict[str, str | None]]:
        return [self._copies[k].to_record() for k in sorted(self._copies)]

    def restore(self, records: list[dict[str, str | None]]) -> None:
        self._copies.clear()
        for raw in records:
            item = BookCopy.from_record(dict(raw))
            self._copies[item.copy_id] = item


class JsonCatalogRepo:
    """UTF-8 JSON file adapter using atomic temp-file replacement."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def _read_all(self) -> dict[str, BookCopy]:
        if not self._path.exists():
            return {}
        try:
            raw_text = self._path.read_text(encoding="utf-8")
            parsed = json.loads(raw_text)
        except (OSError, json.JSONDecodeError) as exc:
            raise PersistenceError(
                f"Failed to read catalog JSON {self._path}: {exc}"
            ) from exc

        if not isinstance(parsed, list):
            raise PersistenceError(
                f"Corrupt catalog file {self._path}: expected a JSON list."
            )

        loaded: dict[str, BookCopy] = {}
        for entry in parsed:
            if not isinstance(entry, dict):
                raise PersistenceError(
                    "Invalid catalog entry: expected JSON object."
                )
            try:
                item = BookCopy.from_record(entry)
            except ValueError as exc:
                raise PersistenceError(str(exc)) from exc
            loaded[item.copy_id] = item
        return loaded

    def _write_all(self, items: dict[str, BookCopy]) -> None:
        payload = [items[k].to_record() for k in sorted(items)]
        serialized = json.dumps(payload, indent=2, ensure_ascii=False)
        tmp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path.write_text(serialized, encoding="utf-8")
            tmp_path.replace(self._path)
        except OSError as exc:
            raise PersistenceError(
                f"Failed to write catalog JSON {self._path}: {exc}"
            ) from exc

    def get(self, copy_id: str) -> BookCopy | None:
        return self._read_all().get(copy_id)

    def save(self, copy_item: BookCopy) -> None:
        items = self._read_all()
        items[copy_item.copy_id] = copy.deepcopy(copy_item)
        self._write_all(items)

    def list_all(self) -> list[BookCopy]:
        items = self._read_all()
        return [items[k] for k in sorted(items)]

    def delete(self, copy_id: str) -> bool:
        items = self._read_all()
        if copy_id not in items:
            return False
        del items[copy_id]
        self._write_all(items)
        return True

    def snapshot(self) -> list[dict[str, str | None]]:
        items = self._read_all()
        return [items[k].to_record() for k in sorted(items)]

    def restore(self, records: list[dict[str, str | None]]) -> None:
        rebuilt: dict[str, BookCopy] = {}
        for raw in records:
            item = BookCopy.from_record(dict(raw))
            rebuilt[item.copy_id] = item
        self._write_all(rebuilt)


class LogisticsUnitOfWork(Protocol):
    """Atomic transaction boundary for catalog and delivery writes."""

    @property
    def catalog(self) -> CatalogRepository: ...

    @property
    def deliveries(self) -> list[DeliveryRequest]: ...

    def __enter__(self) -> LogisticsUnitOfWork: ...

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class InMemoryUnitOfWork:
    """Atomic UoW rolling back catalog + deliveries on error or no commit."""

    def __init__(
        self,
        catalog_repo: SnapshotCatalogRepository,
        deliveries: list[DeliveryRequest] | None = None,
    ) -> None:
        self._catalog = catalog_repo
        self._deliveries: list[DeliveryRequest] = (
            deliveries if deliveries is not None else []
        )
        self._committed = False
        self._catalog_snap: list[dict[str, str | None]] | None = None
        self._deliveries_snap: list[DeliveryRequest] | None = None

    @property
    def catalog(self) -> CatalogRepository:
        return self._catalog

    @property
    def deliveries(self) -> list[DeliveryRequest]:
        return self._deliveries

    def __enter__(self) -> InMemoryUnitOfWork:
        self._committed = False
        self._catalog_snap = self._catalog.snapshot()
        self._deliveries_snap = list(self._deliveries)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None or not self._committed:
            self.rollback()

    def commit(self) -> None:
        self._committed = True

    def rollback(self) -> None:
        if self._catalog_snap is not None:
            self._catalog.restore(self._catalog_snap)
        if self._deliveries_snap is not None:
            self._deliveries[:] = self._deliveries_snap
