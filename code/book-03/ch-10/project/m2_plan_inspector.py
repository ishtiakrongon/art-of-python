"""Milestone 2: Automated EXPLAIN QUERY PLAN parser & verifier."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class QueryPlanReport:
    sql: str
    steps: tuple[str, ...]

    @property
    def summary(self) -> str:
        return " | ".join(self.steps)

    @property
    def uses_full_scan(self) -> bool:
        return any(step.startswith("SCAN ") for step in self.steps)

    @property
    def uses_index(self) -> bool:
        return any(
            step.startswith("SEARCH ")
            and ("USING INDEX" in step or "USING COVERING INDEX" in step)
            for step in self.steps
        )

    @property
    def uses_covering_index(self) -> bool:
        return any(
            step.startswith("SEARCH ") and "USING COVERING INDEX" in step
            for step in self.steps
        )


def inspect_query_plan(
    conn: sqlite3.Connection,
    sql: str,
    params: tuple[object, ...] = (),
) -> QueryPlanReport:
    """Run SQLite EXPLAIN QUERY PLAN and return a structured report."""
    rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
    steps = tuple(str(row[3]) for row in rows)
    return QueryPlanReport(sql=" ".join(sql.split()), steps=steps)
