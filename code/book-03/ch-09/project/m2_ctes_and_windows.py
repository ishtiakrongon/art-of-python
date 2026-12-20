"""Milestone 2: CTEs and Window Functions for top rooms & running revenue."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RankedRoomRevenue:
    room_type: str
    room_number: str
    revenue_yen: int
    rank_in_type: int


@dataclass(frozen=True, slots=True)
class DailyRevenuePoint:
    check_in_date: str
    daily_revenue_yen: int
    running_total_yen: int


def top_rooms_per_type(
    conn: sqlite3.Connection, top_n: int = 1
) -> list[RankedRoomRevenue]:
    """Rank every room inside its room_type using CTE + ROW_NUMBER()."""
    if top_n < 1:
        raise ValueError("top_n must be >= 1")
    rows = conn.execute(
        """
        WITH room_revenue AS (
            SELECT
                r.room_type,
                r.room_number,
                COALESCE(SUM(b.nights * b.nightly_rate_yen), 0)
                    AS revenue_yen
            FROM rooms AS r
            LEFT JOIN bookings AS b
                ON b.room_id = r.id
               AND b.status != 'CANCELLED'
            GROUP BY r.id, r.room_type, r.room_number
        ),
        ranked AS (
            SELECT
                room_type,
                room_number,
                revenue_yen,
                ROW_NUMBER() OVER (
                    PARTITION BY room_type
                    ORDER BY revenue_yen DESC, room_number ASC
                ) AS rank_in_type
            FROM room_revenue
        )
        SELECT room_type, room_number, revenue_yen, rank_in_type
        FROM ranked
        WHERE rank_in_type <= ?
        ORDER BY room_type, rank_in_type
        """,
        (top_n,),
    ).fetchall()
    return [
        RankedRoomRevenue(
            room_type=row["room_type"],
            room_number=row["room_number"],
            revenue_yen=row["revenue_yen"],
            rank_in_type=row["rank_in_type"],
        )
        for row in rows
    ]


def daily_running_revenue(
    conn: sqlite3.Connection,
) -> list[DailyRevenuePoint]:
    """Compute daily revenue and cumulative running total in one query."""
    rows = conn.execute(
        """
        WITH daily AS (
            SELECT
                check_in_date,
                SUM(nights * nightly_rate_yen) AS daily_revenue_yen
            FROM bookings
            WHERE status != 'CANCELLED'
            GROUP BY check_in_date
        )
        SELECT
            check_in_date,
            daily_revenue_yen,
            SUM(daily_revenue_yen) OVER (
                ORDER BY check_in_date
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            ) AS running_total_yen
        FROM daily
        ORDER BY check_in_date
        """
    ).fetchall()
    return [
        DailyRevenuePoint(
            check_in_date=row["check_in_date"],
            daily_revenue_yen=row["daily_revenue_yen"],
            running_total_yen=row["running_total_yen"],
        )
        for row in rows
    ]
