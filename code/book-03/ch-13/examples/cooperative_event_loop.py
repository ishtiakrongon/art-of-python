"""Demonstrate cooperative event-loop interleaving with asyncio.TaskGroup."""

from __future__ import annotations

import asyncio
import time


async def fetch_partner_rate(
    partner: str, delay_s: float, rate_yen: int
) -> tuple[str, int]:
    """Simulate an async network I/O call yielding control during await."""
    await asyncio.sleep(delay_s)
    return partner, rate_yen


async def collect_rates_concurrently() -> list[tuple[str, int]]:
    """Run three I/O waits concurrently using structured TaskGroup."""
    partners = [
        ("KyotoDirect", 0.03, 18_500),
        ("KansaiStay", 0.03, 17_900),
        ("NipponTravel", 0.03, 19_200),
    ]
    tasks: list[asyncio.Task[tuple[str, int]]] = []
    async with asyncio.TaskGroup() as tg:
        for name, delay_s, yen in partners:
            tasks.append(
                tg.create_task(fetch_partner_rate(name, delay_s, yen))
            )
    return [task.result() for task in tasks]


if __name__ == "__main__":
    start = time.perf_counter()
    results = asyncio.run(collect_rates_concurrently())
    elapsed_ms = (time.perf_counter() - start) * 1000
    print(f"Fetched {len(results)} rates in ~{elapsed_ms:.0f}ms (not 90ms):")
    for partner, yen in results:
        print(f"  {partner}: ¥{yen:,}")
