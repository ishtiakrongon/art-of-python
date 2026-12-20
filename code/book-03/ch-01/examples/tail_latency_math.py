"""Quantify tail-latency amplification across fan-out RPCs."""

from __future__ import annotations

import math


def tail_amplification(p_slow: float, fanout: int) -> float:
    """Return P(at least one slow dependency) = 1 - (1 - p)^k."""
    if not 0.0 <= p_slow <= 1.0:
        raise ValueError("p_slow must be between 0.0 and 1.0.")
    if fanout < 1:
        raise ValueError("fanout must be >= 1.")
    return 1.0 - (1.0 - p_slow) ** fanout


def nearest_rank_percentile(samples: list[float], pct: float) -> float:
    """Compute the nearest-rank percentile (e.g., 50, 95, 99)."""
    if not samples:
        raise ValueError("samples must not be empty.")
    if not 0.0 < pct <= 100.0:
        raise ValueError("pct must be in (0, 100].")
    ordered = sorted(samples)
    rank = math.ceil((pct / 100.0) * len(ordered)) - 1
    return ordered[max(0, rank)]


if __name__ == "__main__":
    for k in (1, 5, 10, 20, 50, 100):
        prob = tail_amplification(0.01, k) * 100
        print(f"Fan-out k={k:>3}: {prob:5.1f}% of requests hit a p99 tail")
