"""Pythonic Command: when Callable is enough vs. stateful Undo Command."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


# 1. Fire-and-forget job queue (no undo): plain Callable wins!
def run_jobs(jobs: list[Callable[[], str]]) -> list[str]:
    return [job() for job in jobs]


# 2. Reversible action (needs prior state for undo): Command Protocol wins!
class UndoableCommand(Protocol):
    def execute(self) -> None: ...

    def undo(self) -> None: ...


class ApplyDiscountCommand:
    def __init__(self, invoice: dict[str, int], amount: int) -> None:
        self._invoice = invoice
        self._amount = amount
        self._previous_total: int | None = None

    def execute(self) -> None:
        self._previous_total = self._invoice["total"]
        self._invoice["total"] = max(0, self._previous_total - self._amount)

    def undo(self) -> None:
        if self._previous_total is not None:
            self._invoice["total"] = self._previous_total


if __name__ == "__main__":
    results = run_jobs([lambda: "email sent", lambda: "receipt archived"])
    print("Jobs:", results)

    bill = {"total": 12_000}
    cmd = ApplyDiscountCommand(bill, 2_500)
    cmd.execute()
    print("After discount:", bill["total"])
    cmd.undo()
    print("After undo:    ", bill["total"])
