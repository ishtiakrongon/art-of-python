"""Allow-listed query parser rejecting arbitrary filter/sort injection."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qs

ALLOWED_STATUSES = frozenset({"confirmed", "checked_in", "cancelled"})
ALLOWED_SORT_COLUMNS: dict[str, str] = {
    "created_at": "created_at",
    "total_yen": "total_yen",
}
DEFAULT_LIMIT = 20
MAX_LIMIT = 100


@dataclass(frozen=True)
class BookingQuery:
    status: str | None
    min_total_yen: int | None
    sort_column: str
    sort_dir: str
    limit: int


def parse_booking_query(query_string: str) -> BookingQuery:
    """Parse raw URL query string using strict allow-lists and limit caps."""
    raw = parse_qs(query_string, keep_blank_values=True)
    allowed_params = {"status", "min_total_yen", "sort", "limit"}
    unknown = sorted(set(raw) - allowed_params)
    if unknown:
        raise ValueError(f"Unknown query parameter(s): {', '.join(unknown)}")

    status: str | None = None
    if "status" in raw:
        status = raw["status"][0]
        if status not in ALLOWED_STATUSES:
            raise ValueError(f"Unsupported status filter: '{status}'.")

    min_total_yen: int | None = None
    if "min_total_yen" in raw:
        try:
            min_total_yen = int(raw["min_total_yen"][0])
        except ValueError as exc:
            raise ValueError("min_total_yen must be an integer.") from exc
        if min_total_yen < 0:
            raise ValueError("min_total_yen must be non-negative.")

    sort_raw = raw.get("sort", ["-created_at"])[0]
    sort_dir = "desc" if sort_raw.startswith("-") else "asc"
    sort_key = sort_raw.lstrip("-+")
    if sort_key not in ALLOWED_SORT_COLUMNS:
        raise ValueError(f"Unsupported sort field: '{sort_key}'.")

    limit_raw = raw.get("limit", [str(DEFAULT_LIMIT)])[0]
    try:
        limit = int(limit_raw)
    except ValueError as exc:
        raise ValueError("limit must be an integer.") from exc
    if not (1 <= limit <= MAX_LIMIT):
        raise ValueError(f"limit must be between 1 and {MAX_LIMIT}.")

    return BookingQuery(
        status=status,
        min_total_yen=min_total_yen,
        sort_column=ALLOWED_SORT_COLUMNS[sort_key],
        sort_dir=sort_dir,
        limit=limit,
    )


if __name__ == "__main__":
    print(
        parse_booking_query("status=confirmed&min_total_yen=20000&limit=10")
    )
