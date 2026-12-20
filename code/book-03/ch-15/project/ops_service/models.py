"""Domain models, RFC 9457 problem details, and typed service exceptions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    GUEST = "guest"
    STAFF = "staff"
    ADMIN = "admin"


class BookingStatus(StrEnum):
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class UserAccount:
    user_id: str
    email: str
    role: Role
    password_hash: str


@dataclass(frozen=True)
class Room:
    room_id: str
    name: str
    rate_yen: int

    def to_dict(self) -> dict[str, object]:
        return {
            "room_id": self.room_id,
            "name": self.name,
            "rate_yen": self.rate_yen,
        }


@dataclass(frozen=True)
class Booking:
    booking_id: str
    room_id: str
    owner_id: str
    check_in: str
    check_out: str
    status: BookingStatus
    notes: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "booking_id": self.booking_id,
            "room_id": self.room_id,
            "owner_id": self.owner_id,
            "check_in": self.check_in,
            "check_out": self.check_out,
            "status": self.status.value,
            "notes": self.notes,
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class TokenClaims:
    subject: str
    role: Role
    token_id: str
    issued_at: int
    expires_at: int


@dataclass(frozen=True)
class PageResult[T]:
    items: tuple[T, ...]
    next_cursor: str | None


@dataclass(frozen=True)
class ProblemDetail:
    """RFC 9457 application/problem+json payload."""

    error_type: str
    title: str
    status: int
    detail: str
    instance: str
    request_id: str

    def to_dict(self) -> dict[str, object]:
        return {
            "type": self.error_type,
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
            "instance": self.instance,
            "request_id": self.request_id,
        }


class AppError(Exception):
    """Base domain exception mapped cleanly to RFC 9457 HTTP responses."""

    status_code: int = 500
    error_type: str = "https://ops.hotel.example/errors/internal"
    title: str = "Internal Server Error"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class ValidationError(AppError):
    status_code = 422
    error_type = "https://ops.hotel.example/errors/validation"
    title = "Validation Error"


class UnauthorizedError(AppError):
    status_code = 401
    error_type = "https://ops.hotel.example/errors/unauthorized"
    title = "Unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    error_type = "https://ops.hotel.example/errors/forbidden"
    title = "Forbidden"


class NotFoundError(AppError):
    status_code = 404
    error_type = "https://ops.hotel.example/errors/not-found"
    title = "Resource Not Found"


class ConflictError(AppError):
    status_code = 409
    error_type = "https://ops.hotel.example/errors/conflict"
    title = "Conflict"


class RateLimitError(AppError):
    status_code = 429
    error_type = "https://ops.hotel.example/errors/rate-limited"
    title = "Too Many Requests"

    def __init__(self, detail: str, retry_after_s: int) -> None:
        super().__init__(detail)
        self.retry_after_s = max(1, retry_after_s)
