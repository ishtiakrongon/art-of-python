"""Comparing Pythonic Callable strategies against a stateful Protocol."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class RankPolicy(Protocol):
    """Protocol for strategies that carry configuration or state."""

    def __call__(self, scores: list[int]) -> list[int]: ...


def ascending_sort(scores: list[int]) -> list[int]:
    """Plain function: ideal when a strategy needs zero state."""
    return sorted(scores)


def descending_sort(scores: list[int]) -> list[int]:
    """Plain function for highest-first ordering."""
    return sorted(scores, reverse=True)


class TopKPolicy:
    """Stateful strategy object when configuration travels with behavior."""

    def __init__(self, limit: int) -> None:
        if limit <= 0:
            raise ValueError("limit must be positive.")
        self.limit = limit

    def __call__(self, scores: list[int]) -> list[int]:
        return sorted(scores, reverse=True)[: self.limit]


def publish_leaderboard(
    scores: list[int],
    strategy: Callable[[list[int]], list[int]] | RankPolicy,
) -> list[int]:
    return strategy(scores)


if __name__ == "__main__":
    raw = [82, 95, 74, 91, 88]
    print("Ascending:", publish_leaderboard(raw, ascending_sort))
    print("Descending:", publish_leaderboard(raw, descending_sort))
    print("Top 3:", publish_leaderboard(raw, TopKPolicy(limit=3)))
