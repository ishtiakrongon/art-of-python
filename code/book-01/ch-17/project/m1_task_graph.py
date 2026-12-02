"""Milestone 1: Validated directed dependency graph of ScheduledTask nodes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ScheduledTask:
    """Immutable task descriptor with integer priority (1 = highest)."""

    task_id: str
    title: str
    priority: int = 5

    def __post_init__(self) -> None:
        if not self.task_id.strip():
            raise ValueError("task_id must not be empty.")
        if not self.title.strip():
            raise ValueError("title must not be empty.")
        if self.priority < 1:
            raise ValueError("priority must be >= 1.")


class TaskGraph:
    """Stores tasks and directed prerequisite edges (prereq -> dependent)."""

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
        """Declare that `task_id` cannot run until `depends_on` finishes."""
        if task_id not in self._tasks:
            raise KeyError(f"Unknown task: {task_id!r}")
        if depends_on not in self._tasks:
            raise KeyError(f"Unknown prerequisite: {depends_on!r}")
        if task_id == depends_on:
            raise ValueError(f"Task {task_id!r} cannot depend on itself.")
        if task_id not in self._dependents[depends_on]:
            self._dependents[depends_on].append(task_id)
            self._in_degree[task_id] += 1

    def ready_task_ids(self) -> list[str]:
        return sorted(tid for tid, deg in self._in_degree.items() if deg == 0)


def main() -> None:
    graph = TaskGraph()
    graph.add_task(ScheduledTask("T-01", "Guest checkout", priority=1))
    graph.add_task(ScheduledTask("T-02", "Strip linens", priority=2))
    graph.add_dependency("T-02", depends_on="T-01")
    print("Initially ready tasks:", graph.ready_task_ids())


if __name__ == "__main__":
    main()
