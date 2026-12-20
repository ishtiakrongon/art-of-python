"""RFC 9457 Problem Details (application/problem+json) representation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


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
class ProblemDetail:
    type_uri: str
    title: str
    status: int
    detail: str
    instance: str
    errors: tuple[FieldIssue, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": self.type_uri,
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
            "instance": self.instance,
        }
        if self.errors:
            payload["errors"] = [e.to_dict() for e in self.errors]
        return payload


if __name__ == "__main__":
    problem = ProblemDetail(
        type_uri="https://api.sakurainn.example/problems/validation-error",
        title="Validation Failed",
        status=422,
        detail="One or more request fields failed schema validation.",
        instance="/v2/bookings",
        errors=(
            FieldIssue(
                "nights",
                "invalid_type",
                "Must be an integer between 1 and 30.",
            ),
            FieldIssue(
                "guest_name", "too_short", "Must be at least 2 characters."
            ),
        ),
    )
    print(json.dumps(problem.to_dict(), indent=2))
