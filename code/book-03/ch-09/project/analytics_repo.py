"""Complete Reference: N+1-Free SQL Reporting & Occupancy Analytics Repo."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from types import TracebackType


class QueryBudgetExceededError(RuntimeError):
    """Raised when code exceeds its allowed SQL query budget."""


class QueryBudgetGuard:
    """Trace and bound SQL query counts via sqlite3.set_trace_callback."""

    def __init__(self, conn: sqlite3.Connection, max_queries: int) -> None:
        if max_queries < 1:
            raise ValueError("max_queries must be >= 1")
        self._conn = conn
        self._max_queries = max_queries
        self.queries: list[str] = []

    def __enter__(self) -> QueryBudgetGuard:
        self.queries.clear()
        self._conn.set_trace_callback(self.queries.append)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._conn.set_trace_callback(None)
        if exc_type is None and len(self.queries) > self._max_queries:
            raise QueryBudgetExceededError(
                f"Executed {len(self.queries)} SQL queries; "
                f"budget allowed at most {self._max_queries}."
            )


@dataclass(frozen=True, slots=True)
class RoomOccupancySummary:
    room_number: str
    room_type: str
    booking_count: int
    total_nights: int
    total_revenue_yen: int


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


@dataclass(frozen=True, slots=True)
class HighValueRoomType:
    room_type: str
    total_revenue_yen: int
    active_bookings: int


def create_seeded_analytics_db() -> sqlite3.Connection:
    """Create a deterministic in-memory dataset for hotel analytics."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
        CREATE TABLE guests (
            id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            loyalty_tier TEXT NOT NULL
        ) STRICT;

        CREATE TABLE rooms (
            id INTEGER PRIMARY KEY,
            room_number TEXT NOT NULL UNIQUE,
            room_type TEXT NOT NULL,
            base_rate_yen INTEGER NOT NULL
        ) STRICT;

        CREATE TABLE bookings (
            id INTEGER PRIMARY KEY,
            booking_code TEXT NOT NULL UNIQUE,
            guest_id INTEGER NOT NULL REFERENCES guests(id),
            room_id INTEGER NOT NULL REFERENCES rooms(id),
            check_in_date TEXT NOT NULL,
            nights INTEGER NOT NULL CHECK (nights > 0),
            nightly_rate_yen INTEGER NOT NULL CHECK (nightly_rate_yen > 0),
            status TEXT NOT NULL
        ) STRICT;

        INSERT INTO guests VALUES
            (1, 'Aoi Tanaka', 'aoi@example.jp', 'GOLD'),
            (2, 'Ren Sato', 'ren@example.jp', 'SILVER'),
            (3, 'Yuki Mori', 'yuki@example.jp', 'STANDARD');

        INSERT INTO rooms VALUES
            (1, '201', 'STANDARD', 18000),
            (2, '202', 'STANDARD', 18000),
            (3, '305', 'DELUXE',   28000),
            (4, '306', 'DELUXE',   28000),
            (5, '401', 'SUITE',    45000);

        INSERT INTO bookings VALUES
            (1, 'BK-01', 1, 1, '2026-05-01', 2, 16500, 'CHECKED_OUT'),
            (2, 'BK-02', 2, 1, '2026-05-04', 3, 18000, 'CONFIRMED'),
            (3, 'BK-03', 3, 2, '2026-05-02', 2, 18000, 'CHECKED_OUT'),
            (4, 'BK-04', 1, 3, '2026-05-01', 3, 26000, 'CHECKED_OUT'),
            (5, 'BK-05', 2, 4, '2026-05-03', 1, 28000, 'CANCELLED'),
            (6, 'BK-06', 3, 3, '2026-05-05', 2, 28000, 'CONFIRMED'),
            (7, 'BK-07', 1, 5, '2026-05-02', 2, 42000, 'CHECKED_IN');
        """
    )
    return conn


class HotelAnalyticsRepository:
    """Set-based, parameterized, N+1-free hotel reporting repository."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def find_guest_by_email(self, email: str) -> dict[str, object] | None:
        row = self._conn.execute(
            """
            SELECT id, full_name, email, loyalty_tier
            FROM guests
            WHERE email = ?
            """,
            (email,),
        ).fetchone()
        return dict(row) if row is not None else None

    def room_occupancy_summaries(self) -> list[RoomOccupancySummary]:
        rows = self._conn.execute(
            """
            SELECT
                r.room_number,
                r.room_type,
                COUNT(b.id) AS booking_count,
                COALESCE(SUM(b.nights), 0) AS total_nights,
                COALESCE(SUM(b.nights * b.nightly_rate_yen), 0)
                    AS total_revenue_yen
            FROM rooms AS r
            LEFT JOIN bookings AS b
                ON b.room_id = r.id
               AND b.status != 'CANCELLED'
            GROUP BY r.id, r.room_number, r.room_type
            ORDER BY r.room_number
            """
        ).fetchall()
        return [
            RoomOccupancySummary(
                room_number=row["room_number"],
                room_type=row["room_type"],
                booking_count=row["booking_count"],
                total_nights=row["total_nights"],
                total_revenue_yen=row["total_revenue_yen"],
            )
            for row in rows
        ]

    def top_rooms_per_type(self, top_n: int = 1) -> list[RankedRoomRevenue]:
        if top_n < 1:
            raise ValueError("top_n must be >= 1")
        rows = self._conn.execute(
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

    def daily_running_revenue(self) -> list[DailyRevenuePoint]:
        rows = self._conn.execute(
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

    def high_value_room_types(
        self, min_revenue_yen: int
    ) -> list[HighValueRoomType]:
        rows = self._conn.execute(
            """
            SELECT
                r.room_type,
                SUM(b.nights * b.nightly_rate_yen) AS total_revenue_yen,
                COUNT(b.id) AS active_bookings
            FROM rooms AS r
            INNER JOIN bookings AS b ON b.room_id = r.id
            WHERE b.status != 'CANCELLED'
            GROUP BY r.room_type
            HAVING SUM(b.nights * b.nightly_rate_yen) >= ?
            ORDER BY total_revenue_yen DESC
            """,
            (min_revenue_yen,),
        ).fetchall()
        return [
            HighValueRoomType(
                room_type=row["room_type"],
                total_revenue_yen=row["total_revenue_yen"],
                active_bookings=row["active_bookings"],
            )
            for row in rows
        ]


def main() -> None:
    conn = create_seeded_analytics_db()
    repo = HotelAnalyticsRepository(conn)

    with QueryBudgetGuard(conn, max_queries=1) as g1:
        summaries = repo.room_occupancy_summaries()
    print(f"Occupancy Summary ({len(g1.queries)} SQL query):")
    for s in summaries:
        print(
            f"  Room {s.room_number} ({s.room_type}): "
            f"{s.booking_count} stays, {s.total_nights} nights, "
            f"¥{s.total_revenue_yen:,}"
        )

    with QueryBudgetGuard(conn, max_queries=1) as g2:
        leaders = repo.top_rooms_per_type(top_n=1)
    print(f"Top Room Per Type ({len(g2.queries)} SQL query):")
    for r in leaders:
        print(f"  {r.room_type}: Room {r.room_number} (¥{r.revenue_yen:,})")

    with QueryBudgetGuard(conn, max_queries=1) as g3:
        curve = repo.daily_running_revenue()
    print(f"Cumulative Revenue ({len(g3.queries)} SQL query):")
    for pt in curve:
        print(
            f"  {pt.check_in_date}: +¥{pt.daily_revenue_yen:,} "
            f"-> running ¥{pt.running_total_yen:,}"
        )
    conn.close()


if __name__ == "__main__":
    main()
