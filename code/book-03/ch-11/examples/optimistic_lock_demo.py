"""Optimistic Concurrency Control (OCC) preventing lost updates."""

from __future__ import annotations

import sqlite3


class VersionConflictError(RuntimeError):
    """Maps to HTTP 409 Conflict when a worker writes a stale row version."""


def update_room_rate_optimistic(
    conn: sqlite3.Connection,
    room_id: int,
    expected_version: int,
    new_rate_yen: int,
) -> int:
    """Update only if version still matches; return the new version number."""
    cur = conn.execute(
        """
        UPDATE rooms
        SET base_rate_yen = ?, version = version + 1
        WHERE id = ? AND version = ?
        """,
        (new_rate_yen, room_id, expected_version),
    )
    if cur.rowcount == 0:
        raise VersionConflictError(
            f"Room {room_id} was modified concurrently "
            f"(stale version={expected_version})."
        )
    return expected_version + 1


def run_occ_demo() -> dict[str, object]:
    """Simulate two workers reading version=1 and racing to update."""
    conn = sqlite3.connect(":memory:", isolation_level=None)
    conn.execute(
        """
        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE,
            base_rate_yen INTEGER NOT NULL,
            version INTEGER NOT NULL DEFAULT 1
        ) STRICT
        """
    )
    conn.execute(
        "INSERT INTO rooms (id, room_number, base_rate_yen) "
        "VALUES (1, '201', 18000)"
    )

    # Both Worker A and Worker B read version = 1
    worker_a_ver = conn.execute(
        "SELECT version FROM rooms WHERE id = 1"
    ).fetchone()[0]
    worker_b_ver = conn.execute(
        "SELECT version FROM rooms WHERE id = 1"
    ).fetchone()[0]

    # Worker A commits first -> version advances 1 -> 2
    new_ver = update_room_rate_optimistic(conn, 1, worker_a_ver, 21000)

    # Worker B tries to write using stale version=1 -> rejected (409)!
    b_rejected = False
    try:
        update_room_rate_optimistic(conn, 1, worker_b_ver, 19500)
    except VersionConflictError:
        b_rejected = True

    final_rate, final_ver = conn.execute(
        "SELECT base_rate_yen, version FROM rooms WHERE id = 1"
    ).fetchone()
    conn.close()
    return {
        "worker_a_new_version": new_ver,
        "worker_b_rejected": b_rejected,
        "final_rate_yen": final_rate,
        "final_version": final_ver,
    }


def main() -> None:
    res = run_occ_demo()
    print("Worker A new version:", res["worker_a_new_version"])
    print("Worker B stale write rejected (409):", res["worker_b_rejected"])
    print(
        f"Persisted state: ¥{res['final_rate_yen']:,} "
        f"(v{res['final_version']})"
    )


if __name__ == "__main__":
    main()
