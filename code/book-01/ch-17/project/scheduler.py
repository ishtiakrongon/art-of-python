"""Guided Project — Complete Reference: Priority-Aware Dependency Scheduler.

Combines:
- Adjacency-list directed graph (prerequisites -> dependents)
- Kahn's topological sort with O(V + E) in-degree tracking
- Binary min-heap (`heapq`) keyed by `(priority, task_id)` for deterministic
  priority-ordered execution in O((V + E) log V) time
- Explicit `CycleError` when circular dependencies exist
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass


class SchedulerError(Exception):
    """Base exception for task dependency scheduler failures."""


class DuplicateTaskError(SchedulerError):
    """Raised when registering a task_id that already exists."""


class TaskNotFoundError(SchedulerError):
    """Raised when an edge references an unregistered task_id."""


class CycleError(SchedulerError):
    """Raised when circular dependencies make scheduling impossible."""

    def __init__(self, blocked_task_ids: list[str]) -> None:
        self.blocked_task_ids = tuple(blocked_task_ids)
        joined = ", ".join(blocked_task_ids)
        super().__init__(
            f"Dependency cycle detected involving tasks: {joined}"
        )


@dataclass(frozen=True, slots=True)
class ScheduledTask:
    """Immutable task unit; lower priority integer runs earlier (1 = top)."""

    task_id: str
    title: str
    priority: int = 5

    def __post_init__(self) -> None:
        if not self.task_id.strip():
            raise ValueError("task_id must not be blank.")
        if not self.title.strip():
            raise ValueError("title must not be blank.")
        if self.priority < 1:
            raise ValueError("priority must be >= 1.")


class TaskScheduler:
    """Schedules dependent tasks deterministically by priority + task_id."""

    def __init__(self) -> None:
        self._tasks: dict[str, ScheduledTask] = {}
        self._dependents: dict[str, list[str]] = {}
        self._in_degree: dict[str, int] = {}

    def add_task(self, task: ScheduledTask) -> None:
        if task.task_id in self._tasks:
            raise DuplicateTaskError(
                f"Task {task.task_id!r} is already registered."
            )
        self._tasks[task.task_id] = task
        self._dependents[task.task_id] = []
        self._in_degree[task.task_id] = 0

    def add_dependency(self, task_id: str, depends_on: str) -> None:
        """Require `depends_on` to complete before `task_id` can start."""
        if task_id not in self._tasks:
            raise TaskNotFoundError(f"Unknown task_id: {task_id!r}")
        if depends_on not in self._tasks:
            raise TaskNotFoundError(
                f"Unknown prerequisite task_id: {depends_on!r}"
            )
        # Idempotent edge registration avoids double-counting in-degrees.
        if task_id not in self._dependents[depends_on]:
            self._dependents[depends_on].append(task_id)
            self._in_degree[task_id] += 1

    def schedule(self) -> list[ScheduledTask]:
        """Return tasks in deterministic priority-aware topological order."""
        in_degree = dict(self._in_degree)
        # Heap items are `(priority, task_id)` — never raw ScheduledTask,
        # so equal priorities tie-break cleanly on `task_id`!
        ready_heap: list[tuple[int, str]] = []
        for tid, deg in in_degree.items():
            if deg == 0:
                task = self._tasks[tid]
                heapq.heappush(ready_heap, (task.priority, tid))

        execution_plan: list[ScheduledTask] = []
        while ready_heap:
            _, current_id = heapq.heappop(ready_heap)
            execution_plan.append(self._tasks[current_id])

            for dependent_id in self._dependents[current_id]:
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    dep_task = self._tasks[dependent_id]
                    heapq.heappush(
                        ready_heap, (dep_task.priority, dependent_id)
                    )

        if len(execution_plan) != len(self._tasks):
            blocked = sorted(tid for tid, deg in in_degree.items() if deg > 0)
            raise CycleError(blocked)

        return execution_plan

    def render_plan(self) -> str:
        """Compute and format the complete execution plan as a table."""
        plan = self.schedule()
        lines = [
            "PRIORITY-AWARE EXECUTION PLAN",
            "-" * 54,
        ]
        for step, task in enumerate(plan, start=1):
            lines.append(
                f"{step:>2}. [P{task.priority}] {task.task_id:<6} | "
                f"{task.title}"
            )
        lines.append("-" * 54)
        lines.append(f"Total scheduled tasks: {len(plan)}")
        return "\n".join(lines)


def main() -> None:
    scheduler = TaskScheduler()
    tasks = [
        ScheduledTask("T-01", "Guest checkout confirmation", priority=2),
        ScheduledTask("T-02", "Emergency plumbing check", priority=1),
        ScheduledTask("T-03", "Strip & replace linens", priority=2),
        ScheduledTask("T-04", "Restock minibar", priority=3),
        ScheduledTask("T-05", "VIP supervisor inspection", priority=1),
    ]
    for task in tasks:
        scheduler.add_task(task)

    # Linens and minibar wait for checkout; inspection waits for all three
    scheduler.add_dependency("T-03", depends_on="T-01")
    scheduler.add_dependency("T-04", depends_on="T-01")
    scheduler.add_dependency("T-05", depends_on="T-02")
    scheduler.add_dependency("T-05", depends_on="T-03")
    scheduler.add_dependency("T-05", depends_on="T-04")

    print(scheduler.render_plan())


if __name__ == "__main__":
    main()
