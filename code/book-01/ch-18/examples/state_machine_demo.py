"""Standalone State Machine Demo using StrEnum and a transition table."""

from __future__ import annotations

from enum import StrEnum


class TaskStatus(StrEnum):
    DIRTY = "DIRTY"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    INSPECTING = "INSPECTING"
    CLEAN = "CLEAN"


ALLOWED: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.DIRTY: frozenset({TaskStatus.ASSIGNED}),
    TaskStatus.ASSIGNED: frozenset({TaskStatus.IN_PROGRESS}),
    TaskStatus.IN_PROGRESS: frozenset({TaskStatus.INSPECTING}),
    TaskStatus.INSPECTING: frozenset({TaskStatus.CLEAN, TaskStatus.DIRTY}),
    TaskStatus.CLEAN: frozenset(),
}


def can_transition(current: TaskStatus, target: TaskStatus) -> bool:
    return target in ALLOWED[current]


def main() -> None:
    checks = [
        (TaskStatus.DIRTY, TaskStatus.ASSIGNED),
        (TaskStatus.DIRTY, TaskStatus.CLEAN),
        (TaskStatus.IN_PROGRESS, TaskStatus.CLEAN),
        (TaskStatus.INSPECTING, TaskStatus.DIRTY),
        (TaskStatus.CLEAN, TaskStatus.ASSIGNED),
    ]
    for src, dst in checks:
        verdict = "ALLOWED" if can_transition(src, dst) else "REJECTED"
        print(f"{src.value:<12} -> {dst.value:<12} : {verdict}")


if __name__ == "__main__":
    main()
