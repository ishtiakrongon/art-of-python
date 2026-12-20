"""Application service layer coordinating Auth, Cache, Repo & Telemetry."""

from __future__ import annotations

import hashlib
import json
import secrets
from datetime import date

from .auth import (
    PasswordHasher,
    SignedTokenService,
    require_booking_access,
    require_staff_or_admin,
)
from .models import (
    BookingStatus,
    NotFoundError,
    Role,
    Room,
    TokenClaims,
    UnauthorizedError,
    UserAccount,
    ValidationError,
)
from .repository import OpsRepository
from .resilience import JsonLogSink, MetricsRegistry, TtlLruCache


def _validate_iso_dates(check_in: str, check_out: str) -> None:
    try:
        start = date.fromisoformat(check_in)
        end = date.fromisoformat(check_out)
    except ValueError as exc:
        raise ValidationError(
            "Dates must use YYYY-MM-DD ISO format."
        ) from exc
    if end <= start:
        raise ValidationError("check_out must be strictly after check_in.")


class OpsService:
    """Business logic orchestrating repository transactions, cache & auth."""

    def __init__(
        self,
        repo: OpsRepository,
        hasher: PasswordHasher,
        tokens: SignedTokenService,
        room_cache: TtlLruCache[str, Room],
        logs: JsonLogSink,
        metrics: MetricsRegistry,
    ) -> None:
        self._repo = repo
        self._hasher = hasher
        self._tokens = tokens
        self._room_cache = room_cache
        self._logs = logs
        self._metrics = metrics
        self._booking_seq = 0

    def register_user(
        self, user_id: str, email: str, role: Role, password: str
    ) -> UserAccount:
        normalized = email.strip().lower()
        account = UserAccount(
            user_id=user_id,
            email=normalized,
            role=role,
            password_hash=self._hasher.hash_password(password),
        )
        self._repo.create_user(account)
        return account

    def seed_room(self, room_id: str, name: str, rate_yen: int) -> Room:
        room = self._repo.upsert_room(Room(room_id, name, rate_yen))
        self._room_cache.invalidate(room_id)
        return room

    def login(self, email: str, password: str, *, request_id: str) -> str:
        account = self._repo.get_user_by_email(email.strip().lower())
        if account is None or not self._hasher.verify_password(
            password, account.password_hash
        ):
            self._logs.emit(
                "warning",
                "auth.login_failed",
                request_id=request_id,
                email=email,
            )
            raise UnauthorizedError("Invalid email or password.")
        token = self._tokens.issue(account.user_id, account.role)
        self._metrics.inc("auth_logins_total")
        self._logs.emit(
            "info",
            "auth.login_ok",
            request_id=request_id,
            user_id=account.user_id,
            role=account.role.value,
        )
        return token

    def authenticate(self, authorization_header: str | None) -> TokenClaims:
        if not authorization_header or not authorization_header.startswith(
            "Bearer "
        ):
            raise UnauthorizedError("Missing Bearer authorization header.")
        token = authorization_header.removeprefix("Bearer ").strip()
        return self._tokens.verify(token)

    def list_rooms(self) -> list[dict[str, object]]:
        return [room.to_dict() for room in self._repo.list_rooms()]

    def get_room(self, room_id: str, *, request_id: str) -> dict[str, object]:
        cached = self._room_cache.get(room_id)
        if cached is not None:
            self._metrics.inc("room_cache_hits_total")
            self._logs.emit(
                "info",
                "room.read",
                request_id=request_id,
                room_id=room_id,
                source="cache",
            )
            return cached.to_dict()

        self._metrics.inc("room_cache_misses_total")
        room = self._repo.get_room(room_id)
        if room is None:
            raise NotFoundError(f"Room '{room_id}' not found.")
        self._room_cache.set(room_id, room)
        self._logs.emit(
            "info",
            "room.read",
            request_id=request_id,
            room_id=room_id,
            source="sqlite",
        )
        return room.to_dict()

    def update_room_rate(
        self,
        claims: TokenClaims,
        room_id: str,
        new_rate_yen: int,
        *,
        request_id: str,
    ) -> dict[str, object]:
        require_staff_or_admin(claims)
        if not isinstance(new_rate_yen, int) or new_rate_yen <= 0:
            raise ValidationError("rate_yen must be a positive integer.")
        # Commit to SQLite FIRST, then invalidate cache!
        updated = self._repo.update_room_rate(room_id, new_rate_yen)
        self._room_cache.invalidate(room_id)
        self._metrics.inc("room_cache_invalidations_total")
        self._logs.emit(
            "info",
            "room.rate_updated",
            request_id=request_id,
            room_id=room_id,
            rate_yen=new_rate_yen,
            actor=claims.subject,
        )
        return updated.to_dict()

    def create_booking(
        self,
        claims: TokenClaims,
        *,
        room_id: str,
        check_in: str,
        check_out: str,
        notes: str,
        idempotency_key: str | None,
        request_id: str,
    ) -> tuple[int, dict[str, object], bool]:
        if not room_id.strip():
            raise ValidationError("room_id is required.")
        _validate_iso_dates(check_in, check_out)
        self._booking_seq += 1
        booking_id = f"bk_{self._booking_seq:04d}_{secrets.token_hex(3)}"
        created_at = f"2026-06-01T12:00:{self._booking_seq:02d}Z"
        fingerprint_payload = json.dumps(
            {
                "room_id": room_id,
                "check_in": check_in,
                "check_out": check_out,
                "notes": notes,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        request_hash = hashlib.sha256(fingerprint_payload).hexdigest()

        status_code, body, replayed = self._repo.create_booking_atomic(
            booking_id=booking_id,
            room_id=room_id,
            owner_id=claims.subject,
            check_in=check_in,
            check_out=check_out,
            notes=notes,
            created_at=created_at,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        )
        self._metrics.inc(
            "bookings_replayed_total"
            if replayed
            else "bookings_created_total"
        )
        self._logs.emit(
            "info",
            "booking.created",
            request_id=request_id,
            booking_id=body["booking_id"],
            replayed=replayed,
        )
        return status_code, body, replayed

    def get_booking(
        self, claims: TokenClaims, booking_id: str, *, request_id: str
    ) -> dict[str, object]:
        booking = self._repo.get_booking(booking_id)
        if booking is None:
            raise NotFoundError(f"Booking '{booking_id}' not found.")
        require_booking_access(claims, booking)
        self._logs.emit(
            "info",
            "booking.read",
            request_id=request_id,
            booking_id=booking_id,
        )
        return booking.to_dict()

    def list_bookings(
        self,
        claims: TokenClaims,
        *,
        limit: int,
        cursor: str | None,
        request_id: str,
    ) -> dict[str, object]:
        if limit < 1 or limit > 50:
            raise ValidationError("limit must be between 1 and 50.")
        owner_filter = claims.subject if claims.role is Role.GUEST else None
        page = self._repo.list_bookings_page(
            owner_id=owner_filter, limit=limit, cursor=cursor
        )
        self._logs.emit(
            "info",
            "booking.listed",
            request_id=request_id,
            count=len(page.items),
        )
        return {
            "items": [item.to_dict() for item in page.items],
            "next_cursor": page.next_cursor,
        }

    def patch_booking(
        self,
        claims: TokenClaims,
        booking_id: str,
        *,
        status_raw: str | None,
        notes: str | None,
        request_id: str,
    ) -> dict[str, object]:
        booking = self._repo.get_booking(booking_id)
        if booking is None:
            raise NotFoundError(f"Booking '{booking_id}' not found.")
        require_booking_access(claims, booking)

        next_status: BookingStatus | None = None
        if status_raw is not None:
            try:
                next_status = BookingStatus(status_raw)
            except ValueError as exc:
                raise ValidationError(
                    f"Unsupported booking status '{status_raw}'."
                ) from exc
            if (
                claims.role is Role.GUEST
                and next_status is BookingStatus.CHECKED_IN
            ):
                raise ValidationError(
                    "Only hotel staff can mark a booking checked_in."
                )
        updated = self._repo.patch_booking(
            booking_id, status=next_status, notes=notes
        )
        self._logs.emit(
            "info",
            "booking.patched",
            request_id=request_id,
            booking_id=booking_id,
            status=updated.status.value,
        )
        return updated.to_dict()

    def delete_booking(
        self, claims: TokenClaims, booking_id: str, *, request_id: str
    ) -> None:
        booking = self._repo.get_booking(booking_id)
        if booking is None:
            raise NotFoundError(f"Booking '{booking_id}' not found.")
        require_booking_access(claims, booking)
        self._repo.delete_booking(booking_id)
        self._logs.emit(
            "info",
            "booking.deleted",
            request_id=request_id,
            booking_id=booking_id,
        )

    def healthz(self) -> tuple[int, dict[str, object]]:
        return 200, {"status": "alive"}

    def readyz(self) -> tuple[int, dict[str, object]]:
        if self._repo.ping():
            return 200, {"status": "ready"}
        return 503, {"status": "degraded", "detail": "database unavailable"}
