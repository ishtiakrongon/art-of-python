"""Bound concurrency with Semaphore, enforce timeout, and offload sync I/O."""

from __future__ import annotations

import asyncio
import sqlite3


def _save_snapshot_sync(rows: list[tuple[str, int]]) -> int:
    """Synchronous SQLite write meant to run inside asyncio.to_thread."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE quotes (partner TEXT, rate_yen INTEGER)")
        conn.executemany(
            "INSERT INTO quotes (partner, rate_yen) VALUES (?, ?)", rows
        )
        conn.commit()
        count = conn.execute("SELECT COUNT(*) FROM quotes").fetchone()[0]
        return int(count)
    finally:
        conn.close()


async def bounded_fetch_with_timeout(
    partner: str,
    delay_s: float,
    rate_yen: int,
    sem: asyncio.Semaphore,
    timeout_s: float,
) -> tuple[str, int] | None:
    """Acquire semaphore slot, apply per-call deadline, isolate timeouts."""
    async with sem:
        try:
            async with asyncio.timeout(timeout_s):
                await asyncio.sleep(delay_s)
                return (partner, rate_yen)
        except TimeoutError:
            return None


async def run_pipeline() -> tuple[list[tuple[str, int]], int]:
    sem = asyncio.Semaphore(2)
    feeds = [
        ("FastA", 0.01, 16_000),
        ("FastB", 0.01, 16_500),
        ("SlowC", 0.08, 15_000),
    ]
    tasks: list[asyncio.Task[tuple[str, int] | None]] = []
    async with asyncio.TaskGroup() as tg:
        for name, delay_s, yen in feeds:
            tasks.append(
                tg.create_task(
                    bounded_fetch_with_timeout(name, delay_s, yen, sem, 0.035)
                )
            )
    ok_rows = [row for t in tasks if (row := t.result()) is not None]
    saved = await asyncio.to_thread(_save_snapshot_sync, ok_rows)
    return ok_rows, saved


if __name__ == "__main__":
    rows, saved_count = asyncio.run(run_pipeline())
    print("Completed within deadline:", rows)
    print("Rows persisted off event loop via to_thread:", saved_count)
