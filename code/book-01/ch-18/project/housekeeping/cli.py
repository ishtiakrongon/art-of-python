"""Thin CLI presentation layer: formats tables and dispatches commands."""

from __future__ import annotations

from .domain import HousekeepingTask
from .repository import InMemoryTaskRepository
from .service import HousekeepingService


def render_board(
    tasks: list[HousekeepingTask],
    *,
    title: str = "HOTEL HOUSEKEEPING BOARD",
) -> str:
    """Render a clean tabular board of housekeeping tasks."""
    lines = [
        title,
        "=" * 68,
        f"{'ROOM':<6} | {'PRI':<4} | {'STATUS':<12} | {'STAFF':<14} | NOTES",
        "-" * 68,
    ]
    if not tasks:
        lines.append("(no tasks to display)")
    else:
        for task in tasks:
            staff = task.assigned_to or "-"
            notes = task.notes or "-"
            lines.append(
                f"{task.room_number:<6} | P{task.priority:<3} | "
                f"{task.status.value:<12} | {staff:<14} | {notes}"
            )
    lines.append("=" * 68)
    lines.append(f"Total displayed: {len(tasks)}")
    return "\n".join(lines)


def run_shift_demo(service: HousekeepingService) -> str:
    """Execute a complete shift lifecycle and return the rendered board."""
    service.create_task("302", priority=2, notes="Checkout turnover")
    service.create_task("501", priority=1, notes="VIP early check-in")
    service.create_task("204", priority=3, notes="Standard stayover")

    # VIP room 501 moves all the way through inspection to CLEAN
    service.assign_task("501", "Hana Sato")
    service.start_task("501")
    service.submit_for_inspection("501")
    service.approve_task("501")

    # Room 302 is currently in progress
    service.assign_task("302", "Kenji Mori")
    service.start_task("302")

    board = render_board(
        service.priority_queue(include_clean=True),
        title="SAKURA HOTEL — HOUSEKEEPING SHIFT BOARD",
    )
    counts = service.summary_counts()
    summary = " | ".join(
        f"{status.value}: {count}"
        for status, count in counts.items()
        if count > 0
    )
    return f"{board}\nSummary -> {summary}"


def main() -> None:
    repo = InMemoryTaskRepository()
    service = HousekeepingService(repo)
    print(run_shift_demo(service))


if __name__ == "__main__":
    main()
