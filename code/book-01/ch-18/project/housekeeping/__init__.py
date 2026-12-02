"""Hotel Housekeeping Task Manager — Book I Capstone Package."""

from .domain import (
    ALLOWED_TRANSITIONS,
    DuplicateRoomTaskError,
    HousekeepingError,
    HousekeepingTask,
    InvalidTransitionError,
    PersistenceError,
    TaskNotFoundError,
    TaskStatus,
)
from .repository import (
    InMemoryTaskRepository,
    JsonTaskRepository,
    TaskRepository,
)
from .service import HousekeepingService

__all__ = [
    "ALLOWED_TRANSITIONS",
    "DuplicateRoomTaskError",
    "HousekeepingError",
    "HousekeepingService",
    "HousekeepingTask",
    "InMemoryTaskRepository",
    "InvalidTransitionError",
    "JsonTaskRepository",
    "PersistenceError",
    "TaskNotFoundError",
    "TaskRepository",
    "TaskStatus",
]
