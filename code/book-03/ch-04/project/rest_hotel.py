"""Complete Reference: Hotel Rooms & Bookings REST Resource Service."""

from __future__ import annotations

import io
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from http import HTTPStatus
from typing import Any

REQUIRED_ROOM_FIELDS = ("name", "floor", "nightly_rate_yen", "status")
VALID_ROOM_STATUSES = frozenset({"available", "maintenance"})
ALLOWED_BOOKING_TRANSITIONS: dict[str, frozenset[str]] = {
    "confirmed": frozenset({"checked_in", "cancelled"}),
    "checked_in": frozenset({"checked_out"}),
    "checked_out": frozenset(),
    "cancelled": frozenset(),
}

ROOM_ITEM_RE = re.compile(r"^/rooms/([A-Za-z0-9_-]+)$")
ROOM_BOOKINGS_RE = re.compile(r"^/rooms/([A-Za-z0-9_-]+)/bookings$")
BOOKING_ITEM_RE = re.compile(
    r"^/rooms/([A-Za-z0-9_-]+)/bookings/([A-Za-z0-9_-]+)$"
)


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
            "currency": "JPY",
            "status": self.status,
        }
        if self.notes is not None:
            data["notes"] = self.notes
        return data


@dataclass(frozen=True)
class Booking:
    booking_id: str
    room_id: str
    guest_name: str
    check_in: date
    check_out: date
    total_yen: int
    status: str
    created_at: datetime

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.booking_id,
            "room_id": self.room_id,
            "guest_name": self.guest_name,
            "check_in": self.check_in.isoformat(),
            "check_out": self.check_out.isoformat(),
            "total_yen": self.total_yen,
            "currency": "JPY",
            "status": self.status,
            "created_at": self.created_at.astimezone(UTC).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
        }


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: dict[str, Any] | list[dict[str, Any]] | None = None
    headers: tuple[tuple[str, str], ...] = ()


def apply_merge_patch(
    target: dict[str, Any], patch: dict[str, Any]
) -> dict[str, Any]:
    """Apply RFC 7396 JSON Merge Patch without mutating target."""
    merged = dict(target)
    for key, value in patch.items():
        if value is None:
            merged.pop(key, None)
        elif isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = apply_merge_patch(merged[key], value)
        else:
            merged[key] = value
    return merged


def dates_overlap(
    start_a: date, end_a: date, start_b: date, end_b: date
) -> bool:
    """Return True when two [check_in, check_out) stays overlap."""
    return start_a < end_b and start_b < end_a


class HotelRestApp:
    """Stdlib WSGI REST resource service for rooms and nested bookings."""

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._rooms: dict[str, Room] = {}
        self._bookings: dict[str, Booking] = {}
        self._booking_seq = 0
        self._clock = clock or (lambda: datetime.now(UTC))

    def dispatch(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> HttpResponse:
        verb = method.upper()
        body = payload or {}

        if path == "/rooms":
            if verb == "GET":
                items = [r.to_dict() for r in self._rooms.values()]
                return HttpResponse(200, {"items": items})
            if verb == "POST":
                return self._create_room(body)
            return HttpResponse(
                405,
                {"error": f"Method {verb} not allowed."},
                headers=(("Allow", "GET, POST"),),
            )

        if m := ROOM_ITEM_RE.match(path):
            room_id = m.group(1)
            if verb == "GET":
                return self._get_room(room_id)
            if verb == "PUT":
                return self._put_room(room_id, body)
            if verb == "PATCH":
                return self._patch_room(room_id, body)
            if verb == "DELETE":
                return self._delete_room(room_id)
            return HttpResponse(
                405,
                {"error": f"Method {verb} not allowed."},
                headers=(("Allow", "GET, PUT, PATCH, DELETE"),),
            )

        if m := ROOM_BOOKINGS_RE.match(path):
            room_id = m.group(1)
            if verb == "GET":
                return self._list_room_bookings(room_id)
            if verb == "POST":
                return self._create_booking(room_id, body)
            return HttpResponse(
                405,
                {"error": f"Method {verb} not allowed."},
                headers=(("Allow", "GET, POST"),),
            )

        if m := BOOKING_ITEM_RE.match(path):
            room_id, booking_id = m.group(1), m.group(2)
            if verb == "GET":
                return self._get_booking(room_id, booking_id)
            if verb == "PATCH":
                return self._patch_booking(room_id, booking_id, body)
            return HttpResponse(
                405,
                {"error": f"Method {verb} not allowed."},
                headers=(("Allow", "GET, PATCH"),),
            )

        return HttpResponse(404, {"error": f"Resource '{path}' not found."})

    def _create_room(self, payload: dict[str, Any]) -> HttpResponse:
        missing = [
            f
            for f in ("id", "name", "floor", "nightly_rate_yen")
            if f not in payload or payload[f] is None
        ]
        if missing:
            return HttpResponse(
                422,
                {"error": f"Missing required field(s): {', '.join(missing)}"},
            )
        room_id = str(payload["id"]).strip()
        if room_id in self._rooms:
            return HttpResponse(
                409, {"error": f"Room '{room_id}' already exists."}
            )
        status = str(payload.get("status", "available"))
        if status not in VALID_ROOM_STATUSES:
            return HttpResponse(
                422, {"error": f"Invalid room status: '{status}'."}
            )
        room = Room(
            room_id=room_id,
            name=str(payload["name"]).strip(),
            floor=int(payload["floor"]),
            nightly_rate_yen=int(payload["nightly_rate_yen"]),
            status=status,
            notes=(
                None
                if payload.get("notes") is None
                else str(payload["notes"])
            ),
        )
        self._rooms[room_id] = room
        return HttpResponse(
            201,
            room.to_dict(),
            headers=(("Location", f"/rooms/{room_id}"),),
        )

    def _get_room(self, room_id: str) -> HttpResponse:
        room = self._rooms.get(room_id)
        if room is None:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        return HttpResponse(200, room.to_dict())

    def _put_room(
        self, room_id: str, payload: dict[str, Any]
    ) -> HttpResponse:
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
                        "PUT requires full room representation; "
                        f"missing: {', '.join(missing)}"
                    )
                },
            )
        status = str(payload["status"])
        if status not in VALID_ROOM_STATUSES:
            return HttpResponse(
                422, {"error": f"Invalid room status: '{status}'."}
            )
        replaced = Room(
            room_id=room_id,
            name=str(payload["name"]).strip(),
            floor=int(payload["floor"]),
            nightly_rate_yen=int(payload["nightly_rate_yen"]),
            status=status,
            notes=(
                None
                if payload.get("notes") is None
                else str(payload["notes"])
            ),
        )
        self._rooms[room_id] = replaced
        return HttpResponse(200, replaced.to_dict())

    def _patch_room(
        self, room_id: str, patch: dict[str, Any]
    ) -> HttpResponse:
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
                        "Cannot delete required field(s) via null: "
                        f"{', '.join(missing)}"
                    )
                },
            )
        status = str(merged["status"])
        if status not in VALID_ROOM_STATUSES:
            return HttpResponse(
                422, {"error": f"Invalid room status: '{status}'."}
            )
        updated = Room(
            room_id=room_id,
            name=str(merged["name"]).strip(),
            floor=int(merged["floor"]),
            nightly_rate_yen=int(merged["nightly_rate_yen"]),
            status=status,
            notes=(
                None if merged.get("notes") is None else str(merged["notes"])
            ),
        )
        self._rooms[room_id] = updated
        return HttpResponse(200, updated.to_dict())

    def _delete_room(self, room_id: str) -> HttpResponse:
        if room_id not in self._rooms:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        active = [
            b
            for b in self._bookings.values()
            if b.room_id == room_id
            and b.status in {"confirmed", "checked_in"}
        ]
        if active:
            return HttpResponse(
                409,
                {
                    "error": (
                        f"Room '{room_id}' has active booking(s) "
                        "and cannot be deleted."
                    )
                },
            )
        del self._rooms[room_id]
        return HttpResponse(204, None)

    def _list_room_bookings(self, room_id: str) -> HttpResponse:
        if room_id not in self._rooms:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        items = [
            b.to_dict()
            for b in self._bookings.values()
            if b.room_id == room_id
        ]
        return HttpResponse(200, {"items": items})

    def _create_booking(
        self, room_id: str, payload: dict[str, Any]
    ) -> HttpResponse:
        room = self._rooms.get(room_id)
        if room is None:
            return HttpResponse(
                404, {"error": f"Room '{room_id}' not found."}
            )
        if room.status != "available":
            return HttpResponse(
                409,
                {
                    "error": (
                        f"Room '{room_id}' is '{room.status}' "
                        "and cannot be booked."
                    )
                },
            )
        try:
            check_in = date.fromisoformat(str(payload["check_in"]))
            check_out = date.fromisoformat(str(payload["check_out"]))
            guest_name = str(payload["guest_name"]).strip()
        except KeyError, ValueError:
            return HttpResponse(
                422,
                {
                    "error": (
                        "Provide guest_name and ISO dates check_in/check_out."
                    )
                },
            )
        if not guest_name or check_out <= check_in:
            return HttpResponse(
                422,
                {"error": "guest_name required and check_out > check_in."},
            )
        for existing in self._bookings.values():
            if (
                existing.room_id == room_id
                and existing.status != "cancelled"
                and dates_overlap(
                    check_in, check_out, existing.check_in, existing.check_out
                )
            ):
                return HttpResponse(
                    409,
                    {
                        "error": (
                            f"Room '{room_id}' overlaps booking "
                            f"'{existing.booking_id}'."
                        )
                    },
                )
        self._booking_seq += 1
        booking_id = f"bk-{self._booking_seq:04d}"
        nights = (check_out - check_in).days
        booking = Booking(
            booking_id=booking_id,
            room_id=room_id,
            guest_name=guest_name,
            check_in=check_in,
            check_out=check_out,
            total_yen=nights * room.nightly_rate_yen,
            status="confirmed",
            created_at=self._clock(),
        )
        self._bookings[booking_id] = booking
        return HttpResponse(
            201,
            booking.to_dict(),
            headers=(
                ("Location", f"/rooms/{room_id}/bookings/{booking_id}"),
            ),
        )

    def _get_booking(self, room_id: str, booking_id: str) -> HttpResponse:
        booking = self._bookings.get(booking_id)
        if booking is None or booking.room_id != room_id:
            return HttpResponse(
                404, {"error": f"Booking '{booking_id}' not found."}
            )
        return HttpResponse(200, booking.to_dict())

    def _patch_booking(
        self, room_id: str, booking_id: str, patch: dict[str, Any]
    ) -> HttpResponse:
        existing = self._bookings.get(booking_id)
        if existing is None or existing.room_id != room_id:
            return HttpResponse(
                404, {"error": f"Booking '{booking_id}' not found."}
            )
        target_status = str(patch.get("status", ""))
        allowed = ALLOWED_BOOKING_TRANSITIONS.get(
            existing.status, frozenset()
        )
        if target_status not in allowed:
            return HttpResponse(
                409,
                {
                    "error": (
                        f"Cannot transition booking from '{existing.status}' "
                        f"to '{target_status}'."
                    )
                },
            )
        updated = Booking(
            booking_id=existing.booking_id,
            room_id=existing.room_id,
            guest_name=existing.guest_name,
            check_in=existing.check_in,
            check_out=existing.check_out,
            total_yen=existing.total_yen,
            status=target_status,
            created_at=existing.created_at,
        )
        self._bookings[booking_id] = updated
        return HttpResponse(200, updated.to_dict())

    def __call__(
        self,
        environ: dict[str, Any],
        start_response: Callable[[str, list[tuple[str, str]]], Any],
    ) -> Iterable[bytes]:
        """Minimal WSGI adapter for in-process testing or wsgiref serving."""
        method = str(environ.get("REQUEST_METHOD", "GET"))
        path = str(environ.get("PATH_INFO", "/"))
        length = int(environ.get("CONTENT_LENGTH") or 0)
        raw = environ["wsgi.input"].read(length) if length > 0 else b""
        payload: dict[str, Any] | None = None
        if raw:
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                resp = HttpResponse(400, {"error": "Malformed JSON body."})
                return self._write_wsgi(resp, start_response)
            if not isinstance(parsed, dict):
                resp = HttpResponse(
                    400, {"error": "JSON body must be an object."}
                )
                return self._write_wsgi(resp, start_response)
            payload = parsed

        resp = self.dispatch(method, path, payload)
        return self._write_wsgi(resp, start_response)

    def _write_wsgi(
        self,
        resp: HttpResponse,
        start_response: Callable[[str, list[tuple[str, str]]], Any],
    ) -> list[bytes]:
        phrase = HTTPStatus(resp.status).phrase
        headers = list(resp.headers)
        if resp.body is None:
            start_response(f"{resp.status} {phrase}", headers)
            return []
        encoded = json.dumps(resp.body, sort_keys=True).encode("utf-8")
        headers.append(("Content-Type", "application/json; charset=utf-8"))
        headers.append(("Content-Length", str(len(encoded))))
        start_response(f"{resp.status} {phrase}", headers)
        return [encoded]


def call_wsgi(
    app: HotelRestApp,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[str, dict[str, str], dict[str, Any] | None]:
    """Invoke HotelRestApp directly via WSGI without opening a socket."""
    raw = b"" if body is None else json.dumps(body).encode("utf-8")
    environ: dict[str, Any] = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(raw)),
        "wsgi.input": io.BytesIO(raw),
    }
    captured_status = ""
    captured_headers: dict[str, str] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        nonlocal captured_status, captured_headers
        captured_status = status
        captured_headers = dict(headers)

    chunks = list(app(environ, start_response))
    decoded = json.loads(b"".join(chunks).decode("utf-8")) if chunks else None
    return captured_status, captured_headers, decoded


if __name__ == "__main__":
    fixed_clock = lambda: datetime(2026, 5, 1, 9, 0, 0, tzinfo=UTC)  # noqa: E731
    app = HotelRestApp(clock=fixed_clock)

    st, hdrs, data = call_wsgi(
        app,
        "POST",
        "/rooms",
        {
            "id": "rm-301",
            "name": "Sakura Suite",
            "floor": 3,
            "nightly_rate_yen": 14000,
            "notes": "Mountain view",
        },
    )
    print(f"POST /rooms -> {st} | Location={hdrs.get('Location')}")

    st, _, data = call_wsgi(
        app,
        "PATCH",
        "/rooms/rm-301",
        {"nightly_rate_yen": 15500, "notes": None},
    )
    print(f"PATCH /rooms/rm-301 -> {st} | {data}")

    st, hdrs, data = call_wsgi(
        app,
        "POST",
        "/rooms/rm-301/bookings",
        {
            "guest_name": "Aoi Tanaka",
            "check_in": "2026-05-10",
            "check_out": "2026-05-13",
        },
    )
    loc = hdrs.get("Location")
    print(f"POST /rooms/rm-301/bookings -> {st} | Location={loc}")
    print(f"  total_yen={data['total_yen'] if data else None}")

    st, _, data = call_wsgi(
        app,
        "POST",
        "/rooms/rm-301/bookings",
        {
            "guest_name": "Kenji Sato",
            "check_in": "2026-05-12",
            "check_out": "2026-05-14",
        },
    )
    print(f"Overlap POST -> {st} | {data}")
