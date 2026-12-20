"""Milestone 2: Percentile metrics & tail-latency fan-out amplification."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum


class FailureDomain(StrEnum):
    EDGE = "edge"
    STATELESS_APP = "stateless-app"
    STATEFUL_DATA = "stateful-data"
    EXTERNAL_RPC = "external-rpc"


@dataclass(frozen=True, slots=True)
class LatencyHop:
    name: str
    domain: FailureDomain
    p50_ms: float
    p99_ms: float
    cold_only: bool = False

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Hop name must not be blank.")
        if self.p50_ms < 0 or self.p99_ms < 0:
            raise ValueError("Latencies must be non-negative.")
        if self.p99_ms < self.p50_ms:
            raise ValueError("p99_ms cannot be smaller than p50_ms.")


@dataclass(frozen=True, slots=True)
class TailRiskReport:
    fanout_calls: int
    single_call_tail_prob: float
    amplified_tail_prob: float
    exceeds_sla_budget: bool


def percentile(samples: list[float], pct: float) -> float:
    """Compute nearest-rank percentile for positive latency samples."""
    if not samples:
        raise ValueError("samples must not be empty.")
    if any(s < 0 for s in samples):
        raise ValueError("Latency samples must be non-negative.")
    if not 0.0 < pct <= 100.0:
        raise ValueError("pct must be in (0, 100].")
    ordered = sorted(samples)
    idx = math.ceil((pct / 100.0) * len(ordered)) - 1
    return ordered[max(0, idx)]


def tail_amplification_prob(
    single_tail_prob: float, fanout_calls: int
) -> float:
    """Return P(>= 1 slow downstream call) = 1 - (1 - p)^k."""
    if not 0.0 <= single_tail_prob <= 1.0:
        raise ValueError("single_tail_prob must be in [0.0, 1.0].")
    if fanout_calls < 1:
        raise ValueError("fanout_calls must be >= 1.")
    return 1.0 - (1.0 - single_tail_prob) ** fanout_calls


def evaluate_tail_risk(
    fanout_calls: int,
    single_tail_prob: float = 0.01,
    max_allowed_tail_prob: float = 0.05,
) -> TailRiskReport:
    """Assess whether fan-out breaches the allowed slow-request rate."""
    amplified = tail_amplification_prob(single_tail_prob, fanout_calls)
    return TailRiskReport(
        fanout_calls=fanout_calls,
        single_call_tail_prob=single_tail_prob,
        amplified_tail_prob=round(amplified, 4),
        exceeds_sla_budget=amplified > max_allowed_tail_prob,
    )


if __name__ == "__main__":
    for calls in (1, 3, 12, 50):
        report = evaluate_tail_risk(fanout_calls=calls)
        flag = "BREACH" if report.exceeds_sla_budget else "OK"
        pct = report.amplified_tail_prob * 100
        print(f"fanout={calls:>2} -> {pct:5.2f}% slow [{flag}]")
