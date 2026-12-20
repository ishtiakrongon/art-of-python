"""Intentional bug: unbounded limit and OFFSET drift duplicating rows."""

from __future__ import annotations

import sqlite3


def buggy_offset_page(
    conn: sqlite3.Connection, *, offset: int, limit: int
) -> list[str]:
    """Vulnerable endpoint: no max limit cap and relies on fragile OFFSET."""
    rows = conn.execute(
        """
        SELECT id FROM bookings
        ORDER BY created_at DESC, id DESC
        LIMIT ? OFFSET ?
        """,
        (limit, offset),
    ).fetchall()
    return [row[0] for row in rows]


def trigger_bug() -> None:
    """Show BOTH unbounded limit acceptance AND OFFSET duplicate items."""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE bookings (id TEXT, created_at TEXT)")
    conn.executemany(
        "INSERT INTO bookings VALUES (?, ?)",
        [
            ("bk-0005", "2026-05-05T10:00:00Z"),
            ("bk-0004", "2026-05-04T10:00:00Z"),
            ("bk-0003", "2026-05-03T10:00:00Z"),
            ("bk-0002", "2026-05-02T10:00:00Z"),
        ],
    )

    # Defect 1: Unbounded limit=1_000_000 is blindly accepted!
    unbounded_ok = (
        len(buggy_offset_page(conn, offset=0, limit=1_000_000)) == 4
    )

    # Defect 2: Page 1 fetches bk-0005, bk-0004
    page1 = buggy_offset_page(conn, offset=0, limit=2)

    # A new booking arrives right before the client fetches Page 2!
    conn.execute(
        "INSERT INTO bookings VALUES ('bk-0006', '2026-05-06T10:00:00Z')"
    )

    # Page 2 with OFFSET 2 shifts and returns bk-0004 AGAIN!
    page2 = buggy_offset_page(conn, offset=2, limit=2)
    conn.close()

    duplicates = set(page1) & set(page2)
    if unbounded_ok and duplicates:
        raise AssertionError(
            f"OFFSET drift duplicated {sorted(duplicates)} across pages "
            f"(page1={page1}, page2={page2}) AND accepted limit=1000000!"
        )


if __name__ == "__main__":
    trigger_bug()
