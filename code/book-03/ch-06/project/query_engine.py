"""Complete Reference: Keyset Cursor Pagination & Safe Query Filter Engine."""

from __future__ import annotations

import base64
import json
import sqlite3
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs

ALLOWED_STATUSES = frozenset(
    {"confirmed", "checked_in", "checked_out", "cancelled"}
)
ALLOWED_SORT_FIELDS: dict[str, str] = {
    "created_at": "created_at",
    "total_yen": "total_yen",
}
ALLOWED_PARAMS = frozenset(
    {"status", "room_id", "min_yen", "max_yen", "sort", "limit", "cursor"}
)
DEFAULT_LIMIT = 20
MAX_LIMIT = 100


class QueryContractError(ValueError):
    """Raised when URL filters, sort keys, limits, or cursors are invalid."""


@dataclass(frozen=True)
class QuerySpec:
    status: str | None = None
    room_id: str | None = None
    min_yen: int | None = None
    max_yen: int | None = None
    sort_field: str = "created_at"
    sort_dir: str = "desc"
    limit: int = DEFAULT_LIMIT
    cursor: str | None = None


@dataclass(frozen=True)
class KeysetCursor:
    sort_field: str
    sort_dir: str
    sort_value: str | int
    tie_id: str


@dataclass(frozen=True)
class PageEnvelope:
    items: tuple[dict[str, Any], ...]
    next_cursor: str | None
    has_more: bool
    limit: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": list(self.items),
            "page_info": {
                "limit": self.limit,
                "has_more": self.has_more,
                "next_cursor": self.next_cursor,
            },
        }


def encode_cursor(cursor: KeysetCursor) -> str:
    payload = {
        "v": 1,
        "f": cursor.sort_field,
        "d": cursor.sort_dir,
        "val": cursor.sort_value,
        "id": cursor.tie_id,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(
    token: str, *, expected_field: str, expected_dir: str
) -> KeysetCursor:
    if not token or len(token) > 512:
        raise QueryContractError("Invalid cursor length.")
    padded = token + "=" * (-len(token) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise QueryContractError("Malformed cursor token.") from exc

    if not isinstance(data, dict) or data.get("v") != 1:
        raise QueryContractError("Unsupported cursor version.")

    field = data.get("f")
    direction = data.get("d")
    sort_value = data.get("val")
    tie_id = data.get("id")

    if not isinstance(field, str) or not isinstance(direction, str):
        raise QueryContractError("Cursor sort metadata must be strings.")
    if field != expected_field or direction != expected_dir:
        raise QueryContractError(
            "Cursor does not match requested sort field/direction."
        )
    if (
        isinstance(sort_value, bool)
        or not isinstance(sort_value, (str, int))
        or not isinstance(tie_id, str)
        or not tie_id
    ):
        raise QueryContractError("Corrupted cursor payload.")

    return KeysetCursor(
        sort_field=field,
        sort_dir=direction,
        sort_value=sort_value,
        tie_id=tie_id,
    )


def parse_query_spec(query_string: str) -> QuerySpec:
    params = parse_qs(query_string, keep_blank_values=True)
    unknown = sorted(set(params) - ALLOWED_PARAMS)
    if unknown:
        raise QueryContractError(
            f"Unknown query parameter(s): {', '.join(unknown)}"
        )

    status: str | None = None
    if "status" in params:
        status = params["status"][0].strip()
        if status not in ALLOWED_STATUSES:
            raise QueryContractError(f"Unsupported status: '{status}'.")

    room_id: str | None = None
    if "room_id" in params:
        room_id = params["room_id"][0].strip()
        if not room_id:
            raise QueryContractError("room_id cannot be blank.")

    min_yen = _parse_nonneg_int(params, "min_yen")
    max_yen = _parse_nonneg_int(params, "max_yen")
    if min_yen is not None and max_yen is not None and min_yen > max_yen:
        raise QueryContractError("min_yen cannot exceed max_yen.")

    sort_raw = params.get("sort", ["-created_at"])[0].strip()
    if sort_raw.startswith("-"):
        sort_dir, field_key = "desc", sort_raw[1:]
    else:
        sort_dir, field_key = "asc", sort_raw.lstrip("+")

    if field_key not in ALLOWED_SORT_FIELDS:
        raise QueryContractError(f"Unsupported sort field: '{field_key}'.")

    limit_raw = params.get("limit", [str(DEFAULT_LIMIT)])[0].strip()
    try:
        limit = int(limit_raw)
    except ValueError as exc:
        raise QueryContractError("limit must be an integer.") from exc
    if not (1 <= limit <= MAX_LIMIT):
        raise QueryContractError(
            f"limit must be between 1 and {MAX_LIMIT} (got {limit})."
        )

    cursor_val = params["cursor"][0].strip() if "cursor" in params else None
    return QuerySpec(
        status=status,
        room_id=room_id,
        min_yen=min_yen,
        max_yen=max_yen,
        sort_field=ALLOWED_SORT_FIELDS[field_key],
        sort_dir=sort_dir,
        limit=limit,
        cursor=cursor_val or None,
    )


def _parse_nonneg_int(params: dict[str, list[str]], key: str) -> int | None:
    if key not in params:
        return None
    try:
        val = int(params[key][0].strip())
    except ValueError as exc:
        raise QueryContractError(f"{key} must be an integer.") from exc
    if val < 0:
        raise QueryContractError(f"{key} must be non-negative.")
    return val


class BookingQueryEngine:
    """In-memory SQLite booking store with indexed keyset pagination."""

    def __init__(self) -> None:
        self._conn = sqlite3.connect(":memory:")
        self._conn.execute(
            """
            CREATE TABLE bookings (
                id TEXT PRIMARY KEY,
                room_id TEXT NOT NULL,
                guest_name TEXT NOT NULL,
                status TEXT NOT NULL,
                total_yen INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX idx_created_id ON bookings (created_at, id)"
        )
        self._conn.execute(
            "CREATE INDEX idx_total_id ON bookings (total_yen, id)"
        )

    def close(self) -> None:
        self._conn.close()

    def insert_booking(
        self,
        *,
        booking_id: str,
        room_id: str,
        guest_name: str,
        status: str,
        total_yen: int,
        created_at: str,
    ) -> None:
        self._conn.execute(
            "INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?)",
            (booking_id, room_id, guest_name, status, total_yen, created_at),
        )

    def query(self, query_string: str) -> PageEnvelope:
        """Execute allow-listed filters, stable sort, and keyset seek."""
        spec = parse_query_spec(query_string)
        clauses: list[str] = []
        params: list[Any] = []

        if spec.status is not None:
            clauses.append("status = ?")
            params.append(spec.status)
        if spec.room_id is not None:
            clauses.append("room_id = ?")
            params.append(spec.room_id)
        if spec.min_yen is not None:
            clauses.append("total_yen >= ?")
            params.append(spec.min_yen)
        if spec.max_yen is not None:
            clauses.append("total_yen <= ?")
            params.append(spec.max_yen)

        sort_col = ALLOWED_SORT_FIELDS[spec.sort_field]
        order_kw = "DESC" if spec.sort_dir == "desc" else "ASC"
        cmp_op = "<" if spec.sort_dir == "desc" else ">"

        if spec.cursor is not None:
            anchor = decode_cursor(
                spec.cursor,
                expected_field=spec.sort_field,
                expected_dir=spec.sort_dir,
            )
            clauses.append(
                f"(({sort_col} {cmp_op} ?) "
                f"OR ({sort_col} = ? AND id {cmp_op} ?))"
            )
            params.extend(
                [anchor.sort_value, anchor.sort_value, anchor.tie_id]
            )

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = (
            "SELECT id, room_id, guest_name, status, total_yen, created_at "
            f"FROM bookings {where_sql} "
            f"ORDER BY {sort_col} {order_kw}, id {order_kw} "
            "LIMIT ?"
        )
        rows = self._conn.execute(sql, [*params, spec.limit + 1]).fetchall()
        has_more = len(rows) > spec.limit
        page_rows = rows[: spec.limit]

        items = tuple(
            {
                "id": r[0],
                "room_id": r[1],
                "guest_name": r[2],
                "status": r[3],
                "total_yen": r[4],
                "created_at": r[5],
            }
            for r in page_rows
        )

        next_cursor: str | None = None
        if has_more and items:
            last = items[-1]
            next_cursor = encode_cursor(
                KeysetCursor(
                    sort_field=spec.sort_field,
                    sort_dir=spec.sort_dir,
                    sort_value=last[spec.sort_field],
                    tie_id=str(last["id"]),
                )
            )

        return PageEnvelope(
            items=items,
            next_cursor=next_cursor,
            has_more=has_more,
            limit=spec.limit,
        )


def build_demo_engine() -> BookingQueryEngine:
    engine = BookingQueryEngine()
    sample_rows = [
        (
            "bk-0001",
            "rm-301",
            "Aoi",
            "confirmed",
            28000,
            "2026-05-01T09:00:00Z",
        ),
        (
            "bk-0002",
            "rm-302",
            "Bunta",
            "cancelled",
            14000,
            "2026-05-02T09:00:00Z",
        ),
        (
            "bk-0003",
            "rm-301",
            "Chika",
            "confirmed",
            42000,
            "2026-05-03T09:00:00Z",
        ),
        (
            "bk-0004",
            "rm-401",
            "Daiki",
            "confirmed",
            44000,
            "2026-05-03T09:00:00Z",
        ),
        (
            "bk-0005",
            "rm-301",
            "Emi",
            "confirmed",
            28000,
            "2026-05-04T09:00:00Z",
        ),
    ]
    for bid, rid, guest, st, yen, ts in sample_rows:
        engine.insert_booking(
            booking_id=bid,
            room_id=rid,
            guest_name=guest,
            status=st,
            total_yen=yen,
            created_at=ts,
        )
    return engine


if __name__ == "__main__":
    eng = build_demo_engine()
    p1 = eng.query("status=confirmed&sort=-created_at&limit=2")
    print(
        "Page 1 IDs:",
        [item["id"] for item in p1.items],
        "has_more=",
        p1.has_more,
    )

    # Concurrent insert arrives while client reads Page 1!
    eng.insert_booking(
        booking_id="bk-0006",
        room_id="rm-401",
        guest_name="Fumi",
        status="confirmed",
        total_yen=66000,
        created_at="2026-05-05T09:00:00Z",
    )

    p2 = eng.query(
        f"status=confirmed&sort=-created_at&limit=2&cursor={p1.next_cursor}"
    )
    print(
        "Page 2 IDs (after concurrent insert):",
        [item["id"] for item in p2.items],
        "has_more=",
        p2.has_more,
    )
    eng.close()
