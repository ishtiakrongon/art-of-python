"""Milestone 3: QueryBudgetGuard via sqlite3.set_trace_callback."""

from __future__ import annotations

import sqlite3
from types import TracebackType


class QueryBudgetExceededError(RuntimeError):
    """Raised when a block executes more SQL queries than its N+1 budget."""


class QueryBudgetGuard:
    """Context manager that counts SQL queries and blocks N+1 regressions."""

    def __init__(self, conn: sqlite3.Connection, max_queries: int) -> None:
        if max_queries < 1:
            raise ValueError("max_queries must be >= 1")
        self._conn = conn
        self._max_queries = max_queries
        self.queries: list[str] = []

    def __enter__(self) -> QueryBudgetGuard:
        self.queries.clear()
        self._conn.set_trace_callback(self.queries.append)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self._conn.set_trace_callback(None)
        if exc_type is None and len(self.queries) > self._max_queries:
            raise QueryBudgetExceededError(
                f"Executed {len(self.queries)} SQL queries; "
                f"budget allowed at most {self._max_queries}."
            )
