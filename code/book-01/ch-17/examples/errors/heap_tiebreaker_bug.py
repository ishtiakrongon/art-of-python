"""Debugging Lab: heapq TypeError when priorities tie without a tie-breaker."""

from __future__ import annotations

import heapq
from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduledTask:
    task_id: str
    title: str
    priority: int


def trigger_bug() -> list[tuple[int, ScheduledTask]]:
    """Push (priority, task_obj) directly without a unique tie-breaker."""
    heap: list[tuple[int, ScheduledTask]] = []
    first = ScheduledTask("T-01", "Inspect Room 302", priority=1)
    second = ScheduledTask("T-02", "Replace linens Room 305", priority=1)

    heapq.heappush(heap, (first.priority, first))
    # BUG: Priorities tie (1 == 1), so Python compares `second < first`
    # on ScheduledTask objects, which do NOT implement __lt__!
    heapq.heappush(heap, (second.priority, second))
    return heap


if __name__ == "__main__":
    trigger_bug()
