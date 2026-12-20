"""Complete Reference: Typed Boundary Validator & RFC 9457 API Engine."""

from __future__ import annotations

import io
import json
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date
from http import HTTPStatus
from typing import Any

JSON_CONTENT_TYPE = "application/json; charset=utf-8"
PROBLEM_CONTENT_TYPE = "application/problem+json; charset=utf-8"
PROBLEM_BASE_URI = "https://api.sakurainn.example/problems"

VALID_TIERS = frozenset({"standard", "silver", "gold"})
TIER_DISCOUNT_PCT: dict[str, int] = {
    "standard": 0,
    "silver": 5,
    "gold": 10,
}


@dataclass(frozen=True)
class FieldIssue:
    field: str
    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "field": self.field,
            "code": self.code,
            "message": self.message,
        }


@dataclass(frozen=True)
class CreateBookingCommand:
    room_id: str
    guest_name: str
    check_in: date
    check_out: date
    guests: int
    loyalty_tier: str = "standard"


class BoundaryValidationError(Exception):
    def __init__(self, issues: list[FieldIssue]) -> None:
        super().__init__("Boundary validation failed.")
        self.issues = tuple(issues)


class DomainConflictError(Exception):
    pass


class ResourceNotFoundError(Exception):
    pass


@dataclass(frozen=True)
class ApiResponse:
    status: int
    body: dict[str, Any]
    content_type: str = JSON_CONTENT_TYPE
    headers: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class VersionLifecycle:
    version: str
    deprecated: bool
    sunset_http_date: str | None = None
    successor_prefix: str | None = None

    def headers_for(self, resource_path: str) -> list[tuple[str, str]]:
        if not self.deprecated:
            return []
        result: list[tuple[str, str]] = [("Deprecation", "true")]
        if self.sunset_http_date:
            result.append(("Sunset", self.sunset_http_date))
        if self.successor_prefix:
            target = f"{self.successor_prefix}{resource_path}"
            result.append(("Link", f'<{target}>; rel="successor-version"'))
        return result


LIFECYCLES: dict[str, VersionLifecycle] = {
    "v1": VersionLifecycle(
        version="v1",
        deprecated=True,
        sunset_http_date="Wed, 31 Dec 2026 23:59:59 GMT",
        successor_prefix="/v2",
    ),
    "v2": VersionLifecycle(version="v2", deprecated=False),
}


def validate_booking_payload(payload: Any) -> CreateBookingCommand:
    """Validate untrusted JSON with strict types in one multi-error pass."""
    if not isinstance(payload, dict):
        raise BoundaryValidationError(
            [FieldIssue("$", "invalid_type", "Body must be a JSON object.")]
        )

    issues: list[FieldIssue] = []

    room_id = payload.get("room_id")
    if not isinstance(room_id, str) or not room_id.strip():
        issues.append(
            FieldIssue(
                "room_id", "required", "Must be a non-empty room ID string."
            )
        )

    guest_name = payload.get("guest_name")
    if not isinstance(guest_name, str) or len(guest_name.strip()) < 2:
        issues.append(
            FieldIssue(
                "guest_name",
                "too_short",
                "Must be a string of at least 2 characters.",
            )
        )

    guests = payload.get("guests")
    if isinstance(guests, bool) or not isinstance(guests, int):
        issues.append(
            FieldIssue(
                "guests",
                "invalid_type",
                "Must be an integer (booleans and strings rejected).",
            )
        )
    elif not (1 <= guests <= 6):
        issues.append(
            FieldIssue("guests", "out_of_range", "Must be between 1 and 6.")
        )

    check_in_date: date | None = None
    check_out_date: date | None = None

    raw_in = payload.get("check_in")
    if not isinstance(raw_in, str) or len(raw_in) != 10:
        issues.append(
            FieldIssue("check_in", "invalid_date", "Expected YYYY-MM-DD.")
        )
    else:
        try:
            check_in_date = date.fromisoformat(raw_in)
        except ValueError:
            issues.append(
                FieldIssue(
                    "check_in", "invalid_date", "Not a valid calendar date."
                )
            )

    raw_out = payload.get("check_out")
    if not isinstance(raw_out, str) or len(raw_out) != 10:
        issues.append(
            FieldIssue("check_out", "invalid_date", "Expected YYYY-MM-DD.")
        )
    else:
        try:
            check_out_date = date.fromisoformat(raw_out)
        except ValueError:
            issues.append(
                FieldIssue(
                    "check_out", "invalid_date", "Not a valid calendar date."
                )
            )

    if (
        check_in_date is not None
        and check_out_date is not None
        and check_out_date <= check_in_date
    ):
        issues.append(
            FieldIssue(
                "check_out",
                "invalid_range",
                "check_out must be strictly after check_in.",
            )
        )

    tier = payload.get("loyalty_tier", "standard")
    if not isinstance(tier, str) or tier not in VALID_TIERS:
        issues.append(
            FieldIssue(
                "loyalty_tier",
                "invalid_enum",
                "Must be one of: gold, silver, standard.",
            )
        )

    if issues:
        raise BoundaryValidationError(issues)

    assert isinstance(room_id, str)
    assert isinstance(guest_name, str)
    assert isinstance(guests, int) and not isinstance(guests, bool)
    assert check_in_date is not None and check_out_date is not None
    assert isinstance(tier, str)

    return CreateBookingCommand(
        room_id=room_id.strip(),
        guest_name=guest_name.strip(),
        check_in=check_in_date,
        check_out=check_out_date,
        guests=guests,
        loyalty_tier=tier,
    )


def problem_response(
    *,
    slug: str,
    title: str,
    status: int,
    detail: str,
    instance: str,
    errors: tuple[FieldIssue, ...] = (),
    error_id: str | None = None,
    extra_headers: list[tuple[str, str]] | None = None,
) -> ApiResponse:
    body: dict[str, Any] = {
        "type": f"{PROBLEM_BASE_URI}/{slug}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": instance,
    }
    if errors:
        body["errors"] = [e.to_dict() for e in errors]
    if error_id is not None:
        body["error_id"] = error_id
    return ApiResponse(
        status=status,
        body=body,
        content_type=PROBLEM_CONTENT_TYPE,
        headers=tuple(extra_headers or ()),
    )


class ContractBookingApp:
    """Versioned booking API enforcing strict boundary & RFC 9457 errors."""

    def __init__(
        self,
        rooms: dict[str, tuple[int, int]] | None = None,
        *,
        error_id_factory: Callable[[], str] | None = None,
    ) -> None:
        # room_id -> (nightly_rate_yen, max_capacity)
        self._rooms: dict[str, tuple[int, int]] = dict(
            rooms
            or {
                "rm-301": (14000, 2),
                "rm-401": (22000, 4),
            }
        )
        self._bookings: dict[str, dict[str, Any]] = {}
        self._seq = 0
        self._error_id_factory = error_id_factory or (
            lambda: f"err-{uuid.uuid4().hex[:12]}"
        )
        self.logged_errors: list[tuple[str, str]] = []

    def handle_request(
        self, method: str, path: str, raw_body: bytes
    ) -> ApiResponse:
        parts = [p for p in path.split("/") if p]
        if len(parts) < 2 or parts[0] not in LIFECYCLES:
            return problem_response(
                slug="not-found",
                title="Resource Not Found",
                status=404,
                detail=f"Unknown API route '{path}'.",
                instance=path,
            )

        version = parts[0]
        lifecycle = LIFECYCLES[version]
        resource_path = "/" + "/".join(parts[1:])
        ver_headers = lifecycle.headers_for(resource_path)

        try:
            if resource_path == "/bookings" and method.upper() == "POST":
                return self._create_booking(
                    version, path, raw_body, ver_headers
                )
            if resource_path == "/internal-crash" and method.upper() == "GET":
                raise RuntimeError("Simulated database socket failure!")
            return problem_response(
                slug="not-found",
                title="Resource Not Found",
                status=404,
                detail=f"Route '{method.upper()} {path}' does not exist.",
                instance=path,
                extra_headers=ver_headers,
            )
        except BoundaryValidationError as exc:
            return problem_response(
                slug="validation-error",
                title="Validation Failed",
                status=422,
                detail="One or more request fields failed schema validation.",
                instance=path,
                errors=exc.issues,
                extra_headers=ver_headers,
            )
        except ResourceNotFoundError as exc:
            return problem_response(
                slug="not-found",
                title="Resource Not Found",
                status=404,
                detail=str(exc),
                instance=path,
                extra_headers=ver_headers,
            )
        except DomainConflictError as exc:
            return problem_response(
                slug="domain-conflict",
                title="Domain Invariant Violated",
                status=409,
                detail=str(exc),
                instance=path,
                extra_headers=ver_headers,
            )
        except Exception as exc:
            # Record internally with correlation ID; return sanitized 500!
            err_id = self._error_id_factory()
            self.logged_errors.append((err_id, repr(exc)))
            return problem_response(
                slug="internal-error",
                title="Internal Server Error",
                status=500,
                detail=(
                    "An unexpected server error occurred. "
                    "Provide error_id when contacting support."
                ),
                instance=path,
                error_id=err_id,
                extra_headers=ver_headers,
            )

    def _create_booking(
        self,
        version: str,
        instance: str,
        raw_body: bytes,
        ver_headers: list[tuple[str, str]],
    ) -> ApiResponse:
        try:
            parsed = json.loads(raw_body.decode("utf-8"))
        except UnicodeDecodeError, json.JSONDecodeError:
            return problem_response(
                slug="malformed-json",
                title="Malformed JSON",
                status=400,
                detail="Request body could not be parsed as valid JSON.",
                instance=instance,
                extra_headers=ver_headers,
            )

        cmd = validate_booking_payload(parsed)

        room_info = self._rooms.get(cmd.room_id)
        if room_info is None:
            raise ResourceNotFoundError(f"Room '{cmd.room_id}' not found.")

        rate_yen, max_capacity = room_info
        if cmd.guests > max_capacity:
            raise DomainConflictError(
                f"Room '{cmd.room_id}' allows at most {max_capacity} "
                f"guest(s), but {cmd.guests} requested."
            )

        nights = (cmd.check_out - cmd.check_in).days
        gross_yen = nights * rate_yen
        discount_yen = (
            gross_yen * TIER_DISCOUNT_PCT[cmd.loyalty_tier]
        ) // 100
        total_yen = gross_yen - discount_yen

        self._seq += 1
        booking_id = f"bk-{self._seq:04d}"
        record: dict[str, Any] = {
            "id": booking_id,
            "room_id": cmd.room_id,
            "guest_name": cmd.guest_name,
            "check_in": cmd.check_in.isoformat(),
            "check_out": cmd.check_out.isoformat(),
            "guests": cmd.guests,
            "total_yen": total_yen,
            "currency": "JPY",
            "loyalty_tier": cmd.loyalty_tier,
            "discount_yen": discount_yen,
        }
        self._bookings[booking_id] = record

        if version == "v1":
            body: dict[str, Any] = {
                k: record[k]
                for k in (
                    "id",
                    "room_id",
                    "guest_name",
                    "check_in",
                    "check_out",
                    "guests",
                    "total_yen",
                )
            }
        else:
            body = dict(record)

        headers = [
            ("Location", f"/{version}/bookings/{booking_id}"),
            *ver_headers,
        ]
        return ApiResponse(status=201, body=body, headers=tuple(headers))

    def __call__(
        self,
        environ: dict[str, Any],
        start_response: Callable[[str, list[tuple[str, str]]], Any],
    ) -> Iterable[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET"))
        path = str(environ.get("PATH_INFO", "/"))
        length = int(environ.get("CONTENT_LENGTH") or 0)
        raw = environ["wsgi.input"].read(length) if length > 0 else b""
        resp = self.handle_request(method, path, raw)
        encoded = json.dumps(resp.body, sort_keys=True).encode("utf-8")
        headers = [
            ("Content-Type", resp.content_type),
            ("Content-Length", str(len(encoded))),
            *resp.headers,
        ]
        phrase = HTTPStatus(resp.status).phrase
        start_response(f"{resp.status} {phrase}", headers)
        return [encoded]


def call_wsgi(
    app: ContractBookingApp,
    method: str,
    path: str,
    raw_body: bytes = b"",
) -> tuple[str, dict[str, str], dict[str, Any]]:
    environ: dict[str, Any] = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(raw_body)),
        "wsgi.input": io.BytesIO(raw_body),
    }
    captured_status = ""
    captured_headers: dict[str, str] = {}

    def start_response(status: str, headers: list[tuple[str, str]]) -> None:
        nonlocal captured_status, captured_headers
        captured_status = status
        captured_headers = dict(headers)

    payload = b"".join(app(environ, start_response))
    return captured_status, captured_headers, json.loads(payload.decode())


if __name__ == "__main__":
    app = ContractBookingApp(error_id_factory=lambda: "err-2026demo01")

    # 1. Valid v1 request receives Deprecation + Sunset headers
    v1_payload = json.dumps(
        {
            "room_id": "rm-301",
            "guest_name": "Aoi Tanaka",
            "check_in": "2026-05-10",
            "check_out": "2026-05-12",
            "guests": 2,
        }
    ).encode()
    st, hdrs, body = call_wsgi(app, "POST", "/v1/bookings", v1_payload)
    print(
        f"POST /v1/bookings -> {st} | Deprecation={hdrs.get('Deprecation')} "
        f"| Sunset={hdrs.get('Sunset')}"
    )

    # 2. Invalid bool-as-int + date range -> RFC 9457 422 Problem Details
    bad_payload = json.dumps(
        {
            "room_id": "rm-301",
            "guest_name": "A",
            "check_in": "2026-05-12",
            "check_out": "2026-05-10",
            "guests": True,
        }
    ).encode()
    st, hdrs, body = call_wsgi(app, "POST", "/v2/bookings", bad_payload)
    print(
        f"Invalid POST /v2/bookings -> {st} | "
        f"Content-Type={hdrs.get('Content-Type')}"
    )
    print(f"  title={body['title']!r} | issues={len(body['errors'])}")

    # 3. Domain invariant violation -> 409 Problem Details
    overcap = json.dumps(
        {
            "room_id": "rm-301",
            "guest_name": "Kenji Sato",
            "check_in": "2026-05-10",
            "check_out": "2026-05-12",
            "guests": 4,
            "loyalty_tier": "gold",
        }
    ).encode()
    st, _, body = call_wsgi(app, "POST", "/v2/bookings", overcap)
    print(f"Over-capacity POST -> {st} | detail={body['detail']}")

    # 4. Unexpected crash -> sanitized 500 with opaque error_id
    st, _, body = call_wsgi(app, "GET", "/v2/internal-crash")
    print(f"Crash GET -> {st} | error_id={body['error_id']}")
