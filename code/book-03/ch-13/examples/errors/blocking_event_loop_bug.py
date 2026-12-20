"""Intentional async bugs: blocking time.sleep and unbounded task storm."""

from __future__ import annotations

import asyncio
import time


async def buggy_blocking_handler(block_s: float) -> str:
    """BUG 1: Calls synchronous time.sleep inside async def, freezing loop."""
    time.sleep(block_s)
    return "done"


async def heartbeat_counter(ticks_target: int, interval_s: float) -> int:
    """Expects regular cooperative ticks while sibling coroutines run."""
    ticks = 0
    for _ in range(ticks_target):
        await asyncio.sleep(interval_s)
        ticks += 1
    return ticks


async def _run_blocking_demo() -> float:
    start = time.perf_counter()
    # Both tasks should finish in ~0.04s if cooperative, but blocking
    # time.sleep(0.06) stalls the single event-loop thread completely!
    t1 = asyncio.create_task(buggy_blocking_handler(0.06))
    t2 = asyncio.create_task(heartbeat_counter(3, 0.01))
    await asyncio.gather(t1, t2)
    return time.perf_counter() - start


def trigger_blocking_loop_bug() -> None:
    """Prove synchronous time.sleep starves concurrent coroutines."""
    elapsed = asyncio.run(_run_blocking_demo())
    # Heartbeat needed 3 * 0.01s = 0.03s, but could not even start ticking
    # until the 0.06s blocking call finished -> elapsed >= 0.08s!
    if elapsed >= 0.075:
        raise AssertionError(
            f"Event loop starved! Blocking time.sleep delayed concurrent "
            f"heartbeat to {elapsed * 1000:.0f}ms."
        )


async def _run_unbounded_storm(total_jobs: int, max_safe: int) -> int:
    """BUG 2: Fires all coroutines immediately with zero Semaphore limit."""
    in_flight = 0
    peak = 0

    async def worker() -> None:
        nonlocal in_flight, peak
        in_flight += 1
        peak = max(peak, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1

    # No Semaphore -> all total_jobs enter critical I/O section at once!
    await asyncio.gather(*(worker() for _ in range(total_jobs)))
    return peak


def trigger_unbounded_storm_bug() -> None:
    """Prove missing Semaphore lets in-flight concurrency exceed safe cap."""
    max_safe = 3
    peak = asyncio.run(_run_unbounded_storm(total_jobs=12, max_safe=max_safe))
    if peak > max_safe:
        raise AssertionError(
            f"Unbounded task storm! Peak in-flight concurrency hit {peak} "
            f"(safe pool limit was {max_safe})."
        )
