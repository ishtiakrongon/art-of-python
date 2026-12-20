"""Milestone 1: Strict field validator accumulating all errors in one pass."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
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
class CreateBookingCommand:
    room_id: str
    guest_name: str
    check_in: date
    check_out: date
    guests: int
    loyalty_tier: str = "standard"


class ValidationError(Exception):
    """Raised when untrusted boundary input fails schema validation."""

    def __init__(self, issues: list[FieldIssue]) -> None:
        super().__init__("Request validation failed.")
        self.issues = tuple(issues)


VALID_TIERS = frozenset({"standard", "silver", "gold"})


def validate_create_booking(payload: Any) -> CreateBookingCommand:
    """Validate untrusted JSON dict into a typed CreateBookingCommand."""
    if not isinstance(payload, dict):
        raise ValidationError(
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
        raise ValidationError(issues)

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


if __name__ == "__main__":
    try:
        validate_create_booking(
            {
                "room_id": "",
                "guest_name": "A",
                "guests": True,
                "check_in": "2026-05-10",
                "check_out": "2026-05-08",
            }
        )
    except ValidationError as exc:
        print(f"Collected {len(exc.issues)} validation issues:")
        for issue in exc.issues:
            print(f"  - {issue.field} [{issue.code}]: {issue.message}")
