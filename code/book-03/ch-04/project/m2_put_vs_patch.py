"""Milestone 2: Strict PUT full replacement vs RFC 7396 PATCH merge."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

REQUIRED_ROOM_FIELDS = ("name", "floor", "nightly_rate_yen", "status")


@dataclass(frozen=True)
class Room:
    room_id: str
    name: str
    floor: int
    nightly_rate_yen: int
    status: str = "available"
    notes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.room_id,
            "name": self.name,
            "floor": self.floor,
            "nightly_rate_yen": self.nightly_rate_yen,
            "status": self.status,
        }
        if self.notes is not None:
            data["notes"] = self.notes
        return data


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: dict[str, Any] | list[dict[str, Any]] | None = None
    headers: tuple[tuple[str, str], ...] = ()


def apply_merge_patch(
    target: dict[str, Any], patch: dict[str, Any]
) -> dict[str, Any]:
    """Apply RFC 7396 JSON Merge Patch semantics to a dict copy."""
    merged = dict(target)
    for key, value in patch.items():
        if value is None:
            merged.pop(key, None)
        elif isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = apply_merge_patch(merged[key], value)
        else:
            merged[key] = value
    return merged


class RoomUpdateService:
    """Distinguishes strict PUT replacement from RFC 7396 PATCH updates."""

    def __init__(self) -> None:
        self._rooms: dict[str, Room] = {}

    def seed(self, room: Room) -> None:
        self._rooms[room.room_id] = room

    def put_room(self, room_id: str, payload: dict[str, Any]) -> HttpResponse:
        """Full replacement: reject partial payloads missing required keys."""
        if room_id not in self._rooms:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        missing = [
            f
            for f in REQUIRED_ROOM_FIELDS
            if f not in payload or payload[f] is None
        ]
        if missing:
            return HttpResponse(
                400,
                {
                    "error": (
                        "PUT requires complete representation; "
                        f"missing: {', '.join(missing)}"
                    )
                },
            )
        replaced = Room(
            room_id=room_id,
            name=str(payload["name"]).strip(),
            floor=int(payload["floor"]),
            nightly_rate_yen=int(payload["nightly_rate_yen"]),
            status=str(payload["status"]),
            notes=payload.get("notes"),
        )
        self._rooms[room_id] = replaced
        return HttpResponse(200, replaced.to_dict())

    def patch_room(self, room_id: str, patch: dict[str, Any]) -> HttpResponse:
        """Partial update via RFC 7396 JSON Merge Patch."""
        existing = self._rooms.get(room_id)
        if existing is None:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        merged = apply_merge_patch(existing.to_dict(), patch)
        missing = [f for f in REQUIRED_ROOM_FIELDS if f not in merged]
        if missing:
            return HttpResponse(
                422,
                {
                    "error": (
                        "Cannot clear required field(s) with null: "
                        f"{', '.join(missing)}"
                    )
                },
            )
        updated = Room(
            room_id=room_id,
            name=str(merged["name"]).strip(),
            floor=int(merged["floor"]),
            nightly_rate_yen=int(merged["nightly_rate_yen"]),
            status=str(merged["status"]),
            notes=merged.get("notes"),
        )
        self._rooms[room_id] = updated
        return HttpResponse(200, updated.to_dict())
