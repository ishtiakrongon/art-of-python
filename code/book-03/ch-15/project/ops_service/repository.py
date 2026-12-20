"""Transactional SQLite repository with overlap locks & cursor pagination."""

from __future__ import annotations

import base64
import json
import sqlite3
from datetime import UTC, datetime

from .models import (
    Booking,
    BookingStatus,
    ConflictError,
    NotFoundError,
    PageResult,
    Role,
    Room,
    UserAccount,
    ValidationError,
)


def encode_cursor(created_at: str, booking_id: str) -> str:
    raw = json.dumps(
        {"c": created_at, "id": booking_id}, separators=(",", ":")
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def decode_cursor(cursor: str) -> tuple[str, str]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        obj = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        created_at = obj["c"]
        booking_id = obj["id"]
        if not isinstance(created_at, str) or not isinstance(booking_id, str):
            raise ValueError("Invalid cursor fields.")
        return created_at, booking_id
    except (ValueError, KeyError, UnicodeDecodeError) as exc:
        raise ValidationError("Invalid pagination cursor.") from exc


class OpsRepository:
    """Parameterized SQLite data-access layer with BEGIN IMMEDIATE guards."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def ping(self) -> bool:
        try:
            row = self._conn.execute("SELECT 1").fetchone()
            return row is not None and int(row[0]) == 1
        except sqlite3.Error:
            return False

    def create_user(self, account: UserAccount) -> None:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            self._conn.execute(
                "INSERT INTO users (user_id, email, role, password_hash) "
                "VALUES (?, ?, ?, ?)",
                (
                    account.user_id,
                    account.email,
                    account.role.value,
                    account.password_hash,
                ),
            )
            self._conn.execute("COMMIT")
        except sqlite3.IntegrityError as exc:
            self._conn.execute("ROLLBACK")
            raise ConflictError(
                f"Account already exists for '{account.email}'."
            ) from exc

    def get_user_by_email(self, email: str) -> UserAccount | None:
        row = self._conn.execute(
            "SELECT user_id, email, role, password_hash "
            "FROM users WHERE email = ?",
            (email,),
        ).fetchone()
        if row is None:
            return None
        return UserAccount(
            user_id=str(row["user_id"]),
            email=str(row["email"]),
            role=Role(str(row["role"])),
            password_hash=str(row["password_hash"]),
        )

    def upsert_room(self, room: Room) -> Room:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            self._conn.execute(
                "INSERT INTO rooms (room_id, name, rate_yen) "
                "VALUES (?, ?, ?) "
                "ON CONFLICT(room_id) DO UPDATE SET name=excluded.name, "
                "rate_yen=excluded.rate_yen",
                (room.room_id, room.name, room.rate_yen),
            )
            self._conn.execute("COMMIT")
        except sqlite3.IntegrityError as exc:
            self._conn.execute("ROLLBACK")
            raise ValidationError(f"Invalid room attributes: {exc}") from exc
        return room

    def get_room(self, room_id: str) -> Room | None:
        row = self._conn.execute(
            "SELECT room_id, name, rate_yen FROM rooms WHERE room_id = ?",
            (room_id,),
        ).fetchone()
        if row is None:
            return None
        return Room(
            room_id=str(row["room_id"]),
            name=str(row["name"]),
            rate_yen=int(row["rate_yen"]),
        )

    def list_rooms(self) -> list[Room]:
        rows = self._conn.execute(
            "SELECT room_id, name, rate_yen FROM rooms ORDER BY room_id ASC"
        ).fetchall()
        return [
            Room(
                room_id=str(r["room_id"]),
                name=str(r["name"]),
                rate_yen=int(r["rate_yen"]),
            )
            for r in rows
        ]

    def update_room_rate(self, room_id: str, new_rate_yen: int) -> Room:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            cur = self._conn.execute(
                "UPDATE rooms SET rate_yen = ? WHERE room_id = ?",
                (new_rate_yen, room_id),
            )
            if cur.rowcount == 0:
                self._conn.execute("ROLLBACK")
                raise NotFoundError(f"Room '{room_id}' not found.")
            row = self._conn.execute(
                "SELECT room_id, name, rate_yen FROM rooms WHERE room_id = ?",
                (room_id,),
            ).fetchone()
            self._conn.execute("COMMIT")
        except sqlite3.IntegrityError as exc:
            self._conn.execute("ROLLBACK")
            raise ValidationError(f"Invalid room rate: {exc}") from exc
        assert row is not None
        return Room(
            room_id=str(row["room_id"]),
            name=str(row["name"]),
            rate_yen=int(row["rate_yen"]),
        )

    def create_booking_atomic(
        self,
        *,
        booking_id: str,
        room_id: str,
        owner_id: str,
        check_in: str,
        check_out: str,
        notes: str,
        created_at: str,
        idempotency_key: str | None,
        request_hash: str,
    ) -> tuple[int, dict[str, object], bool]:
        """Atomically enforce idempotency and prevent overlapping bookings."""
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            if idempotency_key is not None:
                existing = self._conn.execute(
                    "SELECT owner_id, request_hash, status_code, "
                    "response_json FROM idempotency_keys "
                    "WHERE idempotency_key = ?",
                    (idempotency_key,),
                ).fetchone()
                if existing is not None:
                    self._conn.execute("ROLLBACK")
                    if (
                        str(existing["owner_id"]) != owner_id
                        or str(existing["request_hash"]) != request_hash
                    ):
                        raise ConflictError(
                            "Idempotency-Key already used with a different "
                            "request payload."
                        )
                    cached = json.loads(str(existing["response_json"]))
                    return int(existing["status_code"]), cached, True

            room = self._conn.execute(
                "SELECT room_id FROM rooms WHERE room_id = ?", (room_id,)
            ).fetchone()
            if room is None:
                self._conn.execute("ROLLBACK")
                raise NotFoundError(f"Room '{room_id}' not found.")

            overlap = self._conn.execute(
                "SELECT booking_id FROM bookings "
                "WHERE room_id = ? AND status IN ('confirmed', 'checked_in') "
                "AND check_in < ? AND check_out > ? LIMIT 1",
                (room_id, check_out, check_in),
            ).fetchone()
            if overlap is not None:
                self._conn.execute("ROLLBACK")
                raise ConflictError(
                    f"Room '{room_id}' is already booked for overlapping "
                    f"dates (conflict with '{overlap['booking_id']}')."
                )

            self._conn.execute(
                "INSERT INTO bookings "
                "(booking_id, room_id, owner_id, check_in, check_out, "
                "status, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    booking_id,
                    room_id,
                    owner_id,
                    check_in,
                    check_out,
                    BookingStatus.CONFIRMED.value,
                    notes,
                    created_at,
                ),
            )
            booking = Booking(
                booking_id=booking_id,
                room_id=room_id,
                owner_id=owner_id,
                check_in=check_in,
                check_out=check_out,
                status=BookingStatus.CONFIRMED,
                notes=notes,
                created_at=created_at,
            )
            body = booking.to_dict()

            if idempotency_key is not None:
                self._conn.execute(
                    "INSERT INTO idempotency_keys "
                    "(idempotency_key, owner_id, request_hash, status_code, "
                    "response_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        idempotency_key,
                        owner_id,
                        request_hash,
                        201,
                        json.dumps(body, sort_keys=True),
                        datetime.now(UTC).isoformat(),
                    ),
                )

            self._conn.execute("COMMIT")
            return 201, body, False
        except sqlite3.IntegrityError as exc:
            self._conn.execute("ROLLBACK")
            raise ValidationError(
                f"Booking constraint failed: {exc}"
            ) from exc
        except Exception:
            if self._conn.in_transaction:
                self._conn.execute("ROLLBACK")
            raise

    def get_booking(self, booking_id: str) -> Booking | None:
        row = self._conn.execute(
            "SELECT booking_id, room_id, owner_id, check_in, check_out, "
            "status, notes, created_at FROM bookings WHERE booking_id = ?",
            (booking_id,),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_booking(row)

    def list_bookings_page(
        self,
        *,
        owner_id: str | None,
        limit: int,
        cursor: str | None,
    ) -> PageResult[Booking]:
        params: list[object] = []
        clauses: list[str] = []
        if owner_id is not None:
            clauses.append("owner_id = ?")
            params.append(owner_id)
        if cursor is not None:
            c_time, c_id = decode_cursor(cursor)
            clauses.append(
                "(created_at > ? OR (created_at = ? AND booking_id > ?))"
            )
            params.extend([c_time, c_time, c_id])

        where_sql = f"WHERE {' AND '.join(clauses)} " if clauses else ""
        sql = (
            "SELECT booking_id, room_id, owner_id, check_in, check_out, "
            "status, notes, created_at FROM bookings "
            f"{where_sql}"
            "ORDER BY created_at ASC, booking_id ASC LIMIT ?"
        )
        params.append(limit + 1)
        rows = self._conn.execute(sql, params).fetchall()
        has_more = len(rows) > limit
        page_rows = rows[:limit]
        items = tuple(self._row_to_booking(r) for r in page_rows)
        next_cursor = (
            encode_cursor(items[-1].created_at, items[-1].booking_id)
            if has_more and items
            else None
        )
        return PageResult(items=items, next_cursor=next_cursor)

    def patch_booking(
        self,
        booking_id: str,
        *,
        status: BookingStatus | None,
        notes: str | None,
    ) -> Booking:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            row = self._conn.execute(
                "SELECT booking_id, room_id, owner_id, check_in, check_out, "
                "status, notes, created_at FROM bookings "
                "WHERE booking_id = ?",
                (booking_id,),
            ).fetchone()
            if row is None:
                self._conn.execute("ROLLBACK")
                raise NotFoundError(f"Booking '{booking_id}' not found.")
            next_status = (
                status.value if status is not None else str(row["status"])
            )
            next_notes = notes if notes is not None else str(row["notes"])
            self._conn.execute(
                "UPDATE bookings SET status = ?, notes = ? "
                "WHERE booking_id = ?",
                (next_status, next_notes, booking_id),
            )
            updated = self._conn.execute(
                "SELECT booking_id, room_id, owner_id, check_in, check_out, "
                "status, notes, created_at FROM bookings "
                "WHERE booking_id = ?",
                (booking_id,),
            ).fetchone()
            self._conn.execute("COMMIT")
            assert updated is not None
            return self._row_to_booking(updated)
        except Exception:
            if self._conn.in_transaction:
                self._conn.execute("ROLLBACK")
            raise

    def delete_booking(self, booking_id: str) -> None:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            cur = self._conn.execute(
                "DELETE FROM bookings WHERE booking_id = ?", (booking_id,)
            )
            if cur.rowcount == 0:
                self._conn.execute("ROLLBACK")
                raise NotFoundError(f"Booking '{booking_id}' not found.")
            self._conn.execute("COMMIT")
        except Exception:
            if self._conn.in_transaction:
                self._conn.execute("ROLLBACK")
            raise

    @staticmethod
    def _row_to_booking(row: sqlite3.Row) -> Booking:
        return Booking(
            booking_id=str(row["booking_id"]),
            room_id=str(row["room_id"]),
            owner_id=str(row["owner_id"]),
            check_in=str(row["check_in"]),
            check_out=str(row["check_out"]),
            status=BookingStatus(str(row["status"])),
            notes=str(row["notes"]),
            created_at=str(row["created_at"]),
        )
