"""Domain layer: HousekeepingTask entity, state machine, and domain errors.

Zero I/O, zero JSON, zero CLI formatting — pure business rules only.
"""

from __future__ import annotations

from enum import StrEnum


class HousekeepingError(Exception):
    """Base exception for all hotel housekeeping domain & storage errors."""


class InvalidTransitionError(HousekeepingError):
    """Raised when a task attempts an illegal state machine transition."""


class DuplicateRoomTaskError(HousekeepingError):
    """Raised when creating a second active task for the same room number."""


class TaskNotFoundError(HousekeepingError):
    """Raised when no task exists for the requested room number."""


class PersistenceError(HousekeepingError):
    """Raised by repository adapters when storage I/O or decoding fails."""


class TaskStatus(StrEnum):
    """Lifecycle states for a hotel room housekeeping task."""

    DIRTY = "DIRTY"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    INSPECTING = "INSPECTING"
    CLEAN = "CLEAN"


# Strict forward-only workflow transitions (plus supervisor reject -> DIRTY)
ALLOWED_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.DIRTY: frozenset({TaskStatus.ASSIGNED}),
    TaskStatus.ASSIGNED: frozenset({TaskStatus.IN_PROGRESS}),
    TaskStatus.IN_PROGRESS: frozenset({TaskStatus.INSPECTING}),
    TaskStatus.INSPECTING: frozenset({TaskStatus.CLEAN, TaskStatus.DIRTY}),
    TaskStatus.CLEAN: frozenset(),
}


class HousekeepingTask:
    """Entity guarding room housekeeping invariants and valid transitions."""

    def __init__(
        self,
        room_number: str,
        priority: int = 3,
        *,
        status: TaskStatus = TaskStatus.DIRTY,
        assigned_to: str | None = None,
        notes: str = "",
    ) -> None:
        cleaned_room = room_number.strip()
        if not cleaned_room:
            raise ValueError("room_number must not be blank.")
        if not 1 <= priority <= 5:
            raise ValueError("priority must be between 1 (urgent) and 5.")

        cleaned_assignee = (
            assigned_to.strip() if assigned_to is not None else None
        )
        if status != TaskStatus.DIRTY and not cleaned_assignee:
            raise ValueError(
                f"Status {status.value} requires an assigned staff member."
            )

        self._room_number = cleaned_room
        self._priority = priority
        self._status = status
        self._assigned_to = cleaned_assignee
        self._notes = notes.strip()

    @property
    def room_number(self) -> str:
        return self._room_number

    @property
    def priority(self) -> int:
        return self._priority

    @property
    def status(self) -> TaskStatus:
        return self._status

    @property
    def assigned_to(self) -> str | None:
        return self._assigned_to

    @property
    def notes(self) -> str:
        return self._notes

    def _transition_to(self, target: TaskStatus) -> None:
        allowed = ALLOWED_TRANSITIONS[self._status]
        if target not in allowed:
            raise InvalidTransitionError(
                f"Room {self._room_number}: cannot transition "
                f"{self._status.value} -> {target.value}."
            )
        self._status = target

    def assign(self, staff_name: str) -> None:
        """Assign a dirty room to a housekeeper (DIRTY -> ASSIGNED)."""
        cleaned = staff_name.strip()
        if not cleaned:
            raise ValueError("staff_name must not be blank.")
        # Validate transition BEFORE mutating assigned_to!
        self._transition_to(TaskStatus.ASSIGNED)
        self._assigned_to = cleaned

    def start(self) -> None:
        """Begin cleaning an assigned room (ASSIGNED -> IN_PROGRESS)."""
        self._transition_to(TaskStatus.IN_PROGRESS)

    def submit_for_inspection(self) -> None:
        """Finish cleaning and request check (IN_PROGRESS -> INSPECTING)."""
        self._transition_to(TaskStatus.INSPECTING)

    def approve_clean(self) -> None:
        """Supervisor signs off room as ready (INSPECTING -> CLEAN)."""
        self._transition_to(TaskStatus.CLEAN)

    def reject_inspection(self, reason: str) -> None:
        """Supervisor sends room back for rework (INSPECTING -> DIRTY)."""
        cleaned_reason = reason.strip()
        if not cleaned_reason:
            raise ValueError("Rejection reason must not be blank.")
        self._transition_to(TaskStatus.DIRTY)
        self._assigned_to = None
        self._notes = cleaned_reason

    def to_record(self) -> dict[str, object]:
        """Serialize entity state to a plain JSON-safe dictionary."""
        return {
            "room_number": self._room_number,
            "priority": self._priority,
            "status": self._status.value,
            "assigned_to": self._assigned_to,
            "notes": self._notes,
        }

    @classmethod
    def from_record(cls, record: dict[str, object]) -> HousekeepingTask:
        """Reconstruct and validate a HousekeepingTask from a dict record."""
        room = record.get("room_number")
        priority = record.get("priority")
        raw_status = record.get("status")
        assigned = record.get("assigned_to")
        notes = record.get("notes", "")

        if not isinstance(room, str):
            raise ValueError("Record field 'room_number' must be a string.")
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise ValueError("Record field 'priority' must be an integer.")
        if not isinstance(raw_status, str):
            raise ValueError("Record field 'status' must be a string.")
        if assigned is not None and not isinstance(assigned, str):
            raise ValueError("Record field 'assigned_to' must be str | None.")
        if not isinstance(notes, str):
            raise ValueError("Record field 'notes' must be a string.")

        return cls(
            room_number=room,
            priority=priority,
            status=TaskStatus(raw_status),
            assigned_to=assigned,
            notes=notes,
        )

    def __repr__(self) -> str:
        return (
            f"HousekeepingTask(room={self._room_number!r}, "
            f"priority={self._priority}, status={self._status.value!r}, "
            f"assigned_to={self._assigned_to!r})"
        )
