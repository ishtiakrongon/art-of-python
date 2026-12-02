"""Application service layer orchestrating domain entities & storage."""

from __future__ import annotations

import heapq

from .domain import (
    DuplicateRoomTaskError,
    HousekeepingTask,
    TaskNotFoundError,
    TaskStatus,
)
from .repository import TaskRepository


class HousekeepingService:
    """Use-case coordinator depending ONLY on the TaskRepository Protocol."""

    def __init__(self, repo: TaskRepository) -> None:
        self._repo = repo

    def _require_task(self, room_number: str) -> HousekeepingTask:
        task = self._repo.get(room_number.strip())
        if task is None:
            raise TaskNotFoundError(
                f"No task found for room {room_number!r}."
            )
        return task

    def create_task(
        self, room_number: str, priority: int = 3, notes: str = ""
    ) -> HousekeepingTask:
        cleaned = room_number.strip()
        if self._repo.get(cleaned) is not None:
            raise DuplicateRoomTaskError(
                f"Room {cleaned!r} already has an active housekeeping task."
            )
        task = HousekeepingTask(cleaned, priority=priority, notes=notes)
        self._repo.save(task)
        return task

    def assign_task(
        self, room_number: str, staff_name: str
    ) -> HousekeepingTask:
        task = self._require_task(room_number)
        task.assign(staff_name)
        self._repo.save(task)
        return task

    def start_task(self, room_number: str) -> HousekeepingTask:
        task = self._require_task(room_number)
        task.start()
        self._repo.save(task)
        return task

    def submit_for_inspection(self, room_number: str) -> HousekeepingTask:
        task = self._require_task(room_number)
        task.submit_for_inspection()
        self._repo.save(task)
        return task

    def approve_task(self, room_number: str) -> HousekeepingTask:
        task = self._require_task(room_number)
        task.approve_clean()
        self._repo.save(task)
        return task

    def reject_task(self, room_number: str, reason: str) -> HousekeepingTask:
        task = self._require_task(room_number)
        task.reject_inspection(reason)
        self._repo.save(task)
        return task

    def priority_queue(
        self, *, include_clean: bool = False
    ) -> list[HousekeepingTask]:
        """Return tasks ordered by (priority, room_number) via a min-heap."""
        heap: list[tuple[int, str, HousekeepingTask]] = []
        for task in self._repo.list_all():
            if not include_clean and task.status == TaskStatus.CLEAN:
                continue
            heapq.heappush(heap, (task.priority, task.room_number, task))

        ordered: list[HousekeepingTask] = []
        while heap:
            _, _, task = heapq.heappop(heap)
            ordered.append(task)
        return ordered

    def summary_counts(self) -> dict[TaskStatus, int]:
        counts = {status: 0 for status in TaskStatus}
        for task in self._repo.list_all():
            counts[task.status] += 1
        return counts
