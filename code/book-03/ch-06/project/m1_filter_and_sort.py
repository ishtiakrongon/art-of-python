"""Milestone 1: Allow-listed filter/sort query parser with bounded limit."""

from __future__ import annotations

from dataclasses import dataclass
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
    """Raised when URL query parameters violate the API contract."""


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


def parse_query_spec(query_string: str) -> QuerySpec:
    """Parse query string strictly via allow-lists and bounded limit caps."""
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
            raise QueryContractError(f"Invalid status filter: '{status}'.")

    room_id: str | None = None
    if "room_id" in params:
        room_id = params["room_id"][0].strip()
        if not room_id:
            raise QueryContractError("room_id filter cannot be blank.")

    min_yen = _parse_optional_nonneg_int(params, "min_yen")
    max_yen = _parse_optional_nonneg_int(params, "max_yen")
    if min_yen is not None and max_yen is not None and min_yen > max_yen:
        raise QueryContractError("min_yen cannot exceed max_yen.")

    sort_raw = params.get("sort", ["-created_at"])[0].strip()
    if sort_raw.startswith("-"):
        sort_dir, field_key = "desc", sort_raw[1:]
    else:
        sort_dir, field_key = "asc", sort_raw.lstrip("+")

    if field_key not in ALLOWED_SORT_FIELDS:
        raise QueryContractError(
            f"Unsupported sort field '{field_key}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_SORT_FIELDS))}."
        )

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


def _parse_optional_nonneg_int(
    params: dict[str, list[str]], key: str
) -> int | None:
    if key not in params:
        return None
    try:
        val = int(params[key][0].strip())
    except ValueError as exc:
        raise QueryContractError(f"{key} must be an integer.") from exc
    if val < 0:
        raise QueryContractError(f"{key} must be non-negative.")
    return val


if __name__ == "__main__":
    spec = parse_query_spec(
        "status=confirmed&min_yen=15000&sort=-total_yen&limit=5"
    )
    print(spec)
