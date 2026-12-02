"""Milestone 2: Kahn's Topological Sort with explicit CycleError detection."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass


class CycleError(ValueError):
    """Raised when circular dependencies prevent a valid execution order."""


@dataclass(frozen=True, slots=True)
class ScheduledTask:
    task_id: str
    title: str
    priority: int = 5


class BasicTaskScheduler:
    """Topological scheduler using Kahn's algorithm with a FIFO deque."""

    def __init__(self) -> None:
        self._tasks: dict[str, ScheduledTask] = {}
        self._dependents: dict[str, list[str]] = {}
        self._in_degree: dict[str, int] = {}

    def add_task(self, task: ScheduledTask) -> None:
        if task.task_id in self._tasks:
            raise ValueError(f"Duplicate task_id: {task.task_id!r}")
        self._tasks[task.task_id] = task
        self._dependents[task.task_id] = []
        self._in_degree[task.task_id] = 0

    def add_dependency(self, task_id: str, depends_on: str) -> None:
        if task_id not in self._tasks or depends_on not in self._tasks:
            raise KeyError("Both task_id and depends_on must exist.")
        if task_id not in self._dependents[depends_on]:
            self._dependents[depends_on].append(task_id)
            self._in_degree[task_id] += 1

    def execution_order(self) -> list[ScheduledTask]:
        in_degree = dict(self._in_degree)
        ready: deque[str] = deque(
            tid for tid, deg in in_degree.items() if deg == 0
        )
        ordered: list[ScheduledTask] = []

        while ready:
            current_id = ready.popleft()
            ordered.append(self._tasks[current_id])
            for dependent_id in self._dependents[current_id]:
                in_degree[dependent_id] -= 1
                if in_degree[dependent_id] == 0:
                    ready.append(dependent_id)

        if len(ordered) != len(self._tasks):
            blocked = sorted(tid for tid, deg in in_degree.items() if deg > 0)
            raise CycleError(
                f"Cycle detected involving: {', '.join(blocked)}"
            )
        return ordered


def main() -> None:
    sched = BasicTaskScheduler()
    sched.add_task(ScheduledTask("T-01", "Checkout", priority=2))
    sched.add_task(ScheduledTask("T-02", "Strip linens", priority=1))
    sched.add_task(ScheduledTask("T-03", "Inspect room", priority=3))
    sched.add_dependency("T-02", depends_on="T-01")
    sched.add_dependency("T-03", depends_on="T-02")
    print([t.task_id for t in sched.execution_order()])


if __name__ == "__main__":
    main()
