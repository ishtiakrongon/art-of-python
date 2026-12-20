"""Milestone 3: Keyset SQLite paginator with limit+1 lookahead."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any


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


def build_keyset_predicate(
    sort_col: str,
    sort_dir: str,
    sort_value: str | int,
    tie_id: str,
) -> tuple[str, list[Any]]:
    """Build deterministic SQL tuple-comparison predicate for ASC or DESC."""
    op = "<" if sort_dir == "desc" else ">"
    clause = f"(({sort_col} {op} ?) OR ({sort_col} = ? AND id {op} ?))"
    return clause, [sort_value, sort_value, tie_id]


def fetch_keyset_page(
    conn: sqlite3.Connection,
    *,
    where_clauses: list[str],
    params: list[Any],
    sort_col: str,
    sort_dir: str,
    limit: int,
) -> tuple[list[dict[str, Any]], bool]:
    """Fetch limit + 1 rows to compute exact has_more without COUNT(*)."""
    order_kw = "DESC" if sort_dir == "desc" else "ASC"
    where_sql = (
        f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    )
    # sort_col and order_kw come strictly from allow-listed constants!
    sql = (
        "SELECT id, room_id, guest_name, status, total_yen, created_at "
        f"FROM bookings {where_sql} "
        f"ORDER BY {sort_col} {order_kw}, id {order_kw} "
        "LIMIT ?"
    )
    rows = conn.execute(sql, [*params, limit + 1]).fetchall()
    has_more = len(rows) > limit
    page_rows = rows[:limit]
    items = [
        {
            "id": r[0],
            "room_id": r[1],
            "guest_name": r[2],
            "status": r[3],
            "total_yen": r[4],
            "created_at": r[5],
        }
        for r in page_rows
    ]
    return items, has_more
