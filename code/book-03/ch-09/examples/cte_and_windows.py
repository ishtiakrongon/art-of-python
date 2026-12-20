"""Common Table Expressions (WITH) and SQL Window Functions."""

from __future__ import annotations

import sqlite3


def run_cte_and_window_demo() -> dict[str, list[tuple[object, ...]]]:
    """Compute per-type revenue ranks and cumulative running revenue."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE stay_ledger (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL,
            room_type TEXT NOT NULL,
            check_in_date TEXT NOT NULL,
            revenue_yen INTEGER NOT NULL
        ) STRICT;

        INSERT INTO stay_ledger
            (room_number, room_type, check_in_date, revenue_yen)
        VALUES
            ('201', 'STANDARD', '2026-05-01', 36000),
            ('202', 'STANDARD', '2026-05-02', 54000),
            ('201', 'STANDARD', '2026-05-04', 18000),
            ('305', 'DELUXE',   '2026-05-01', 56000),
            ('306', 'DELUXE',   '2026-05-03', 84000);
        """
    )

    ranked_rooms = [
        (
            row["room_type"],
            row["room_number"],
            row["total_yen"],
            row["type_rank"],
        )
        for row in conn.execute(
            """
            WITH room_totals AS (
                SELECT
                    room_type,
                    room_number,
                    SUM(revenue_yen) AS total_yen
                FROM stay_ledger
                GROUP BY room_type, room_number
            )
            SELECT
                room_type,
                room_number,
                total_yen,
                RANK() OVER (
                    PARTITION BY room_type
                    ORDER BY total_yen DESC
                ) AS type_rank
            FROM room_totals
            ORDER BY room_type, type_rank, room_number
            """
        )
    ]

    running_totals = [
        (row["check_in_date"], row["day_yen"], row["running_yen"])
        for row in conn.execute(
            """
            WITH daily AS (
                SELECT
                    check_in_date,
                    SUM(revenue_yen) AS day_yen
                FROM stay_ledger
                GROUP BY check_in_date
            )
            SELECT
                check_in_date,
                day_yen,
                SUM(day_yen) OVER (
                    ORDER BY check_in_date
                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                ) AS running_yen
            FROM daily
            ORDER BY check_in_date
            """
        )
    ]

    conn.close()
    return {"ranked_rooms": ranked_rooms, "running_totals": running_totals}


def main() -> None:
    out = run_cte_and_window_demo()
    print("Ranked rooms per type:", out["ranked_rooms"])
    print("Running cumulative revenue:", out["running_totals"])


if __name__ == "__main__":
    main()
