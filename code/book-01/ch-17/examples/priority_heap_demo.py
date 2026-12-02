"""Binary Min-Heap with heapq and deterministic (priority, task_id) keys."""

from __future__ import annotations

import heapq
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DispatchJob:
    """Unordered domain record (intentionally NOT order-comparable)."""

    job_id: str
    title: str
    priority: int  # Lower number = higher urgency (1 = urgent)


class PriorityDispatchQueue:
    """Min-heap priority queue with deterministic tie-breaking by job_id."""

    def __init__(self) -> None:
        self._heap: list[tuple[int, str, DispatchJob]] = []

    def push(self, job: DispatchJob) -> None:
        """Push in O(log n) using (priority, job_id) as the sort key."""
        heapq.heappush(self._heap, (job.priority, job.job_id, job))

    def pop(self) -> DispatchJob:
        """Pop highest-urgency job in O(log n) time."""
        if not self._heap:
            raise IndexError("Dispatch queue is empty.")
        _, _, job = heapq.heappop(self._heap)
        return job

    def __len__(self) -> int:
        return len(self._heap)


def main() -> None:
    queue = PriorityDispatchQueue()
    jobs = [
        DispatchJob("J-204", "Restock minibar", priority=3),
        DispatchJob("J-102", "VIP arrival Room 501", priority=1),
        DispatchJob("J-101", "Water leak Room 208", priority=1),
        DispatchJob("J-150", "Deep-clean lobby", priority=2),
    ]
    for job in jobs:
        queue.push(job)

    while queue:
        nxt = queue.pop()
        print(f"[P{nxt.priority}] {nxt.job_id}: {nxt.title}")


if __name__ == "__main__":
    main()
