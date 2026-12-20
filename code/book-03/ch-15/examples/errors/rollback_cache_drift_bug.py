"""Intentional cross-layer bug: cache mutated before transaction rollback."""

from __future__ import annotations

import sqlite3


def trigger_rollback_cache_drift_bug() -> None:
    """Reproduce cache/DB divergence when cache updates before DB commit."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE rooms ("
        "room_id TEXT PRIMARY KEY, "
        "rate_yen INTEGER NOT NULL CHECK (rate_yen > 0))"
    )
    conn.execute(
        "INSERT INTO rooms (room_id, rate_yen) VALUES ('301', 18500)"
    )
    conn.commit()

    cache: dict[str, int] = {"301": 18_500}

    def buggy_update_rate(room_id: str, new_rate: int) -> None:
        # BUG: Mutates cache BEFORE SQLite enforces CHECK constraint & commits!
        cache[room_id] = new_rate
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "UPDATE rooms SET rate_yen = ? WHERE room_id = ?",
                (new_rate, room_id),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()
            # Forgot to invalidate/revert cache after rollback!

    # Attempt an invalid negative rate: SQLite rolls back, cache stays corrupt!
    buggy_update_rate("301", -500)

    db_rate = int(
        conn.execute(
            "SELECT rate_yen FROM rooms WHERE room_id = '301'"
        ).fetchone()[0]
    )
    cached_rate = cache["301"]
    conn.close()

    if cached_rate != db_rate:
        raise AssertionError(
            f"Rollback cache drift! SQLite rolled back to {db_rate}, "
            f"but cache serves corrupted uncommitted value {cached_rate}."
        )
