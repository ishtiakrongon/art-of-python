"""Complete Reference: Backend Latency & Capacity Estimator."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

SECONDS_PER_DAY = 86_400
BYTES_PER_GIB = 1024**3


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
    distinct_failure_domains: tuple[FailureDomain, ...]


@dataclass(frozen=True, slots=True)
class TailRiskReport:
    fanout_calls: int
    single_call_tail_prob: float
    amplified_tail_prob: float
    exceeds_sla_budget: bool


@dataclass(frozen=True, slots=True)
class TrafficProfile:
    daily_active_users: int
    requests_per_user_day: int
    write_ratio: float
    bytes_per_write: int
    avg_response_bytes: int
    peak_multiplier: float = 3.0
    qps_per_worker: float = 120.0
    redundancy_nodes: int = 1

    def __post_init__(self) -> None:
        if self.daily_active_users <= 0:
            raise ValueError("daily_active_users must be positive.")
        if self.requests_per_user_day <= 0:
            raise ValueError("requests_per_user_day must be positive.")
        if not 0.0 <= self.write_ratio <= 1.0:
            raise ValueError("write_ratio must be in [0.0, 1.0].")
        if self.bytes_per_write < 0 or self.avg_response_bytes < 0:
            raise ValueError("Byte sizes must be non-negative.")
        if self.peak_multiplier < 1.0:
            raise ValueError("peak_multiplier must be >= 1.0.")
        if self.qps_per_worker <= 0:
            raise ValueError("qps_per_worker must be positive.")
        if self.redundancy_nodes < 0:
            raise ValueError("redundancy_nodes must be >= 0.")


@dataclass(frozen=True, slots=True)
class CapacityEstimate:
    avg_qps: float
    peak_qps: float
    yearly_storage_gib: float
    peak_egress_mbps: float
    recommended_workers: int


@dataclass(frozen=True, slots=True)
class ArchitectureReport:
    architecture_name: str
    budget: HopBudgetSummary
    tail_risk: TailRiskReport
    capacity: CapacityEstimate


def percentile(samples: list[float], pct: float) -> float:
    """Compute nearest-rank percentile for non-negative latency samples."""
    if not samples:
        raise ValueError("samples must not be empty.")
    if any(s < 0 for s in samples):
        raise ValueError("Latency samples must be non-negative.")
    if not 0.0 < pct <= 100.0:
        raise ValueError("pct must be in (0, 100].")
    ordered = sorted(samples)
    idx = math.ceil((pct / 100.0) * len(ordered)) - 1
    return ordered[max(0, idx)]


def evaluate_hop_budget(hops: list[LatencyHop]) -> HopBudgetSummary:
    """Summarize cold vs. warm keep-alive request budgets."""
    if not hops:
        raise ValueError("At least one LatencyHop is required.")
    cold_p50 = sum(h.p50_ms for h in hops)
    warm_hops = [h for h in hops if not h.cold_only]
    warm_p50 = sum(h.p50_ms for h in warm_hops)
    warm_p99_sum = sum(h.p99_ms for h in warm_hops)
    domains = tuple(dict.fromkeys(h.domain for h in hops))
    return HopBudgetSummary(
        cold_p50_ms=round(cold_p50, 2),
        warm_p50_ms=round(warm_p50, 2),
        warm_p99_sum_ms=round(warm_p99_sum, 2),
        distinct_failure_domains=domains,
    )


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


def estimate_capacity(profile: TrafficProfile) -> CapacityEstimate:
    """Compute QPS, 1-year storage, peak egress, and N+k stateless workers."""
    daily_reqs = profile.daily_active_users * profile.requests_per_user_day
    avg_qps = daily_reqs / SECONDS_PER_DAY
    peak_qps = avg_qps * profile.peak_multiplier

    daily_writes = daily_reqs * profile.write_ratio
    yearly_bytes = daily_writes * profile.bytes_per_write * 365
    yearly_gib = yearly_bytes / BYTES_PER_GIB

    peak_mbps = (peak_qps * profile.avg_response_bytes * 8) / 1_000_000
    base_workers = math.ceil(peak_qps / profile.qps_per_worker)
    recommended_workers = max(2, base_workers + profile.redundancy_nodes)

    return CapacityEstimate(
        avg_qps=round(avg_qps, 2),
        peak_qps=round(peak_qps, 2),
        yearly_storage_gib=round(yearly_gib, 2),
        peak_egress_mbps=round(peak_mbps, 2),
        recommended_workers=recommended_workers,
    )


def evaluate_architecture(
    name: str,
    hops: list[LatencyHop],
    fanout_calls: int,
    profile: TrafficProfile,
    *,
    single_tail_prob: float = 0.01,
    max_allowed_tail_prob: float = 0.05,
) -> ArchitectureReport:
    """Combine hop budget, fan-out tail risk, and capacity planning."""
    return ArchitectureReport(
        architecture_name=name,
        budget=evaluate_hop_budget(hops),
        tail_risk=evaluate_tail_risk(
            fanout_calls=fanout_calls,
            single_tail_prob=single_tail_prob,
            max_allowed_tail_prob=max_allowed_tail_prob,
        ),
        capacity=estimate_capacity(profile),
    )


def format_report(report: ArchitectureReport) -> str:
    """Render an architecture evaluation as a compact console summary."""
    status = "SLA BREACH" if report.tail_risk.exceeds_sla_budget else "OK"
    tail_pct = report.tail_risk.amplified_tail_prob * 100
    lines = [
        f"=== {report.architecture_name} ===",
        (
            f"  Latency (p50) : cold {report.budget.cold_p50_ms:.2f} ms | "
            f"warm {report.budget.warm_p50_ms:.2f} ms"
        ),
        (
            f"  Tail risk     : k={report.tail_risk.fanout_calls} -> "
            f"{tail_pct:.2f}% slow [{status}]"
        ),
        (
            f"  Throughput    : {report.capacity.avg_qps:.2f} avg QPS | "
            f"{report.capacity.peak_qps:.2f} peak QPS"
        ),
        (
            f"  Capacity plan : {report.capacity.yearly_storage_gib:.2f}"
            f" GiB/yr | {report.capacity.peak_egress_mbps:.2f} Mbps | "
            f"{report.capacity.recommended_workers} stateless workers"
        ),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    profile = TrafficProfile(
        daily_active_users=250_000,
        requests_per_user_day=40,
        write_ratio=0.10,
        bytes_per_write=512,
        avg_response_bytes=4_096,
    )
    monolith_hops = [
        LatencyHop("DNS", FailureDomain.EDGE, 18.0, 45.0, cold_only=True),
        LatencyHop("TCP+TLS", FailureDomain.EDGE, 26.0, 60.0, cold_only=True),
        LatencyHop("Reverse Proxy", FailureDomain.EDGE, 1.5, 4.0),
        LatencyHop(
            "Modular Monolith", FailureDomain.STATELESS_APP, 4.5, 14.0
        ),
        LatencyHop("Primary DB", FailureDomain.STATEFUL_DATA, 3.0, 18.0),
    ]
    microservice_hops = [
        *monolith_hops,
        LatencyHop("Pricing RPC", FailureDomain.EXTERNAL_RPC, 6.0, 28.0),
        LatencyHop("Inventory RPC", FailureDomain.EXTERNAL_RPC, 7.5, 34.0),
        LatencyHop("Loyalty RPC", FailureDomain.EXTERNAL_RPC, 5.5, 25.0),
    ]
    mono = evaluate_architecture(
        "Modular Monolith (1 DB hop)", monolith_hops, 2, profile
    )
    micro = evaluate_architecture(
        "Distributed Fan-Out (12 RPCs)", microservice_hops, 12, profile
    )
    print(format_report(mono))
    print()
    print(format_report(micro))
