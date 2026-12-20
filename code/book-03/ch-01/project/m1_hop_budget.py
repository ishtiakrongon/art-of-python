"""Milestone 1: Request hop latency budget with cold/warm reuse modeling."""

from __future__ import annotations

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
class HopBudgetSummary:
    cold_p50_ms: float
    warm_p50_ms: float
    warm_p99_sum_ms: float
    active_hops: tuple[str, ...]


def evaluate_hop_budget(hops: list[LatencyHop]) -> HopBudgetSummary:
    """Summarize cold vs. warm keep-alive request budgets."""
    if not hops:
        raise ValueError("At least one LatencyHop is required.")
    cold_p50 = sum(h.p50_ms for h in hops)
    warm_hops = [h for h in hops if not h.cold_only]
    warm_p50 = sum(h.p50_ms for h in warm_hops)
    warm_p99_sum = sum(h.p99_ms for h in warm_hops)
    return HopBudgetSummary(
        cold_p50_ms=round(cold_p50, 2),
        warm_p50_ms=round(warm_p50, 2),
        warm_p99_sum_ms=round(warm_p99_sum, 2),
        active_hops=tuple(h.name for h in warm_hops),
    )


if __name__ == "__main__":
    sample_hops = [
        LatencyHop("DNS", FailureDomain.EDGE, 18.0, 45.0, cold_only=True),
        LatencyHop("TCP+TLS", FailureDomain.EDGE, 26.0, 60.0, cold_only=True),
        LatencyHop("Reverse Proxy", FailureDomain.EDGE, 1.5, 4.0),
        LatencyHop("API Worker", FailureDomain.STATELESS_APP, 4.0, 12.0),
        LatencyHop("Primary DB", FailureDomain.STATEFUL_DATA, 3.0, 18.0),
    ]
    summary = evaluate_hop_budget(sample_hops)
    print(f"Cold p50     : {summary.cold_p50_ms:.2f} ms")
    print(f"Warm p50     : {summary.warm_p50_ms:.2f} ms")
    print(f"Warm p99 sum : {summary.warm_p99_sum_ms:.2f} ms")
