"""Milestone 2: RFC 9457 Problem Details mapper with opaque 500 error IDs."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

PROBLEM_CONTENT_TYPE = "application/problem+json; charset=utf-8"
PROBLEM_BASE_URI = "https://api.sakurainn.example/problems"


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
class ProblemResponse:
    status: int
    body: dict[str, Any]
    content_type: str = PROBLEM_CONTENT_TYPE


class DomainConflictError(Exception):
    """Raised when a valid command violates current domain state."""


class ResourceNotFoundError(Exception):
    """Raised when a target resource does not exist."""


def build_problem(
    *,
    slug: str,
    title: str,
    status: int,
    detail: str,
    instance: str,
    errors: tuple[FieldIssue, ...] = (),
    error_id: str | None = None,
) -> ProblemResponse:
    """Construct a standards-compliant RFC 9457 Problem Details payload."""
    body: dict[str, Any] = {
        "type": f"{PROBLEM_BASE_URI}/{slug}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": instance,
    }
    if errors:
        body["errors"] = [issue.to_dict() for issue in errors]
    if error_id is not None:
        body["error_id"] = error_id
    return ProblemResponse(status=status, body=body)


def map_exception_to_problem(
    exc: Exception,
    instance: str,
    *,
    issues: tuple[FieldIssue, ...] = (),
    correlation_id: str | None = None,
) -> ProblemResponse:
    """Translate known errors cleanly and hide unexpected tracebacks."""
    if issues:
        return build_problem(
            slug="validation-error",
            title="Validation Failed",
            status=422,
            detail="One or more request fields are invalid.",
            instance=instance,
            errors=issues,
        )
    if isinstance(exc, ResourceNotFoundError):
        return build_problem(
            slug="not-found",
            title="Resource Not Found",
            status=404,
            detail=str(exc),
            instance=instance,
        )
    if isinstance(exc, DomainConflictError):
        return build_problem(
            slug="domain-conflict",
            title="Domain State Conflict",
            status=409,
            detail=str(exc),
            instance=instance,
        )
    # Never expose internal exception messages or tracebacks on 500!
    opaque_id = correlation_id or f"err-{uuid.uuid4().hex[:12]}"
    return build_problem(
        slug="internal-error",
        title="Internal Server Error",
        status=500,
        detail=(
            "An unexpected server error occurred. Quote error_id to support."
        ),
        instance=instance,
        error_id=opaque_id,
    )
