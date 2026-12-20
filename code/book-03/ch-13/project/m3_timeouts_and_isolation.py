"""Milestone 3: Per-call asyncio.timeout, fault isolation & to_thread DB."""

from __future__ import annotations

import asyncio
import sqlite3
from dataclasses import dataclass
from enum import StrEnum


class FetchStatus(StrEnum):
    OK = "ok"
    TIMEOUT = "timeout"
    ERROR = "error"


@dataclass(frozen=True)
class PartnerSpec:
    name: str
    latency_s: float
    quoted_yen: int
    should_fail: bool = False


@dataclass(frozen=True)
class PartnerOutcome:
    partner: str
    status: FetchStatus
    rate_yen: int | None = None
    error: str | None = None


def persist_quotes_sync(
    room_type: str, quotes: list[tuple[str, int]]
) -> list[tuple[str, str, int]]:
    """Synchronous SQLite insert executed off the event loop via to_thread."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute(
            "CREATE TABLE partner_quotes ("
            "partner TEXT NOT NULL, room_type TEXT NOT NULL, "
            "rate_yen INTEGER NOT NULL)"
        )
        conn.executemany(
            "INSERT INTO partner_quotes (partner, room_type, rate_yen) "
            "VALUES (?, ?, ?)",
            [(partner, room_type, rate) for partner, rate in quotes],
        )
        conn.commit()
        rows = conn.execute(
            "SELECT partner, room_type, rate_yen "
            "FROM partner_quotes ORDER BY rate_yen ASC"
        ).fetchall()
        return [(str(r[0]), str(r[1]), int(r[2])) for r in rows]
    finally:
        conn.close()


async def fetch_with_isolation(
    spec: PartnerSpec,
    sem: asyncio.Semaphore,
    timeout_s: float,
) -> PartnerOutcome:
    """Isolate timeouts and upstream errors without cancelling siblings."""
    async with sem:
        try:
            async with asyncio.timeout(timeout_s):
                await asyncio.sleep(spec.latency_s)
                if spec.should_fail:
                    raise RuntimeError("Upstream 502 Bad Gateway")
                return PartnerOutcome(
                    partner=spec.name,
                    status=FetchStatus.OK,
                    rate_yen=spec.quoted_yen,
                )
        except TimeoutError:
            return PartnerOutcome(
                partner=spec.name,
                status=FetchStatus.TIMEOUT,
                error=f"Exceeded {timeout_s:.3f}s deadline",
            )
        except RuntimeError as exc:
            return PartnerOutcome(
                partner=spec.name,
                status=FetchStatus.ERROR,
                error=str(exc),
            )
