"""Complete Chapter 13 Reference: Bounded Async Partner Feed Aggregator."""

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
    """Configuration for a simulated external OTA partner feed."""

    name: str
    latency_s: float
    quoted_yen: int
    should_fail: bool = False


@dataclass(frozen=True)
class PartnerOutcome:
    """Isolated per-partner result so one bad feed never breaks a batch."""

    partner: str
    status: FetchStatus
    rate_yen: int | None = None
    error: str | None = None


@dataclass(frozen=True)
class AggregationReport:
    """Summary returned by PartnerFeedAggregator.aggregate()."""

    room_type: str
    outcomes: tuple[PartnerOutcome, ...]
    best_partner: str | None
    best_rate_yen: int | None
    persisted_count: int
    peak_concurrency: int


def _persist_ok_quotes_sync(
    room_type: str, quotes: list[tuple[str, int]]
) -> int:
    """Offloaded synchronous SQLite persistence (uses :memory: for safety)."""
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
        row = conn.execute("SELECT COUNT(*) FROM partner_quotes").fetchone()
        return int(row[0]) if row is not None else 0
    finally:
        conn.close()


class PartnerFeedAggregator:
    """Aggregate OTA quotes with TaskGroup, Semaphore, timeout & to_thread."""

    def __init__(
        self,
        *,
        max_concurrency: int = 3,
        per_partner_timeout_s: float = 0.05,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least 1.")
        if per_partner_timeout_s <= 0:
            raise ValueError("per_partner_timeout_s must be positive.")
        self._max_concurrency = max_concurrency
        self._timeout_s = per_partner_timeout_s

    async def _fetch_single(
        self,
        spec: PartnerSpec,
        sem: asyncio.Semaphore,
        state: dict[str, int],
    ) -> PartnerOutcome:
        async with sem:
            state["active"] += 1
            if state["active"] > state["peak"]:
                state["peak"] = state["active"]
            try:
                async with asyncio.timeout(self._timeout_s):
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
                    error=f"Exceeded {self._timeout_s:.3f}s deadline",
                )
            except RuntimeError as exc:
                return PartnerOutcome(
                    partner=spec.name,
                    status=FetchStatus.ERROR,
                    error=str(exc),
                )
            finally:
                # Runs cleanly on return, error, OR asyncio.CancelledError!
                state["active"] -= 1

    async def aggregate(
        self, room_type: str, specs: list[PartnerSpec]
    ) -> AggregationReport:
        sem = asyncio.Semaphore(self._max_concurrency)
        state = {"active": 0, "peak": 0}
        tasks: list[asyncio.Task[PartnerOutcome]] = []

        async with asyncio.TaskGroup() as tg:
            for spec in specs:
                tasks.append(
                    tg.create_task(self._fetch_single(spec, sem, state))
                )

        outcomes = tuple(task.result() for task in tasks)
        ok_quotes = [
            (o.partner, o.rate_yen)
            for o in outcomes
            if o.status is FetchStatus.OK and o.rate_yen is not None
        ]
        best_partner: str | None = None
        best_rate_yen: int | None = None
        if ok_quotes:
            best_partner, best_rate_yen = min(
                ok_quotes, key=lambda pair: pair[1]
            )

        persisted = await asyncio.to_thread(
            _persist_ok_quotes_sync, room_type, ok_quotes
        )
        return AggregationReport(
            room_type=room_type,
            outcomes=outcomes,
            best_partner=best_partner,
            best_rate_yen=best_rate_yen,
            persisted_count=persisted,
            peak_concurrency=state["peak"],
        )


def run_demo() -> None:
    specs = [
        PartnerSpec("KyotoDirect", latency_s=0.015, quoted_yen=18_500),
        PartnerSpec("KansaiStay", latency_s=0.012, quoted_yen=17_900),
        PartnerSpec("NipponTravel", latency_s=0.018, quoted_yen=19_200),
        PartnerSpec("SlowLegacyOTA", latency_s=0.090, quoted_yen=16_500),
        PartnerSpec(
            "FlakyPartner",
            latency_s=0.010,
            quoted_yen=17_000,
            should_fail=True,
        ),
    ]
    aggregator = PartnerFeedAggregator(
        max_concurrency=2, per_partner_timeout_s=0.04
    )
    report = asyncio.run(aggregator.aggregate("deluxe-twin", specs))
    print(f"Room type: {report.room_type}")
    print(f"Peak in-flight concurrency: {report.peak_concurrency} (cap=2)")
    for item in report.outcomes:
        detail = (
            f"¥{item.rate_yen:,}"
            if item.rate_yen is not None
            else (item.error or "unknown")
        )
        print(f"  [{item.status.upper():7}] {item.partner}: {detail}")
    print(
        f"Best rate: {report.best_partner} @ ¥{report.best_rate_yen:,} "
        f"(persisted={report.persisted_count})"
    )


if __name__ == "__main__":
    run_demo()
