"""Milestone 1: Core Room resource model, 201 Created + Location, and 204."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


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


class RoomResourceService:
    """In-memory REST resource controller for hotel rooms."""

    def __init__(self) -> None:
        self._rooms: dict[str, Room] = {}

    def create_room(self, payload: dict[str, Any]) -> HttpResponse:
        room_id = str(payload["id"]).strip()
        if room_id in self._rooms:
            return HttpResponse(
                409, {"error": f"Room '{room_id}' already exists."}
            )
        room = Room(
            room_id=room_id,
            name=str(payload["name"]).strip(),
            floor=int(payload["floor"]),
            nightly_rate_yen=int(payload["nightly_rate_yen"]),
            status=str(payload.get("status", "available")),
            notes=payload.get("notes"),
        )
        self._rooms[room_id] = room
        return HttpResponse(
            status=201,
            body=room.to_dict(),
            headers=(("Location", f"/rooms/{room_id}"),),
        )

    def get_room(self, room_id: str) -> HttpResponse:
        room = self._rooms.get(room_id)
        if room is None:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        return HttpResponse(200, room.to_dict())

    def delete_room(self, room_id: str) -> HttpResponse:
        if room_id not in self._rooms:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        del self._rooms[room_id]
        return HttpResponse(204, None)


if __name__ == "__main__":
    svc = RoomResourceService()
    created = svc.create_room(
        {
            "id": "rm-301",
            "name": "Sakura Suite",
            "floor": 3,
            "nightly_rate_yen": 14000,
            "notes": "Mountain view",
        }
    )
    print(f"POST /rooms -> {created.status} headers={created.headers}")
    deleted = svc.delete_room("rm-301")
    print(f"DELETE /rooms/rm-301 -> {deleted.status} body={deleted.body}")
