"""Milestone 3: Back-of-the-envelope QPS, storage, egress & replica plan."""

from __future__ import annotations

import math
from dataclasses import dataclass

SECONDS_PER_DAY = 86_400
BYTES_PER_GIB = 1024**3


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


if __name__ == "__main__":
    hotel_api = TrafficProfile(
        daily_active_users=250_000,
        requests_per_user_day=40,
        write_ratio=0.10,
        bytes_per_write=512,
        avg_response_bytes=4_096,
    )
    cap = estimate_capacity(hotel_api)
    print(f"Avg / Peak QPS  : {cap.avg_qps:.2f} / {cap.peak_qps:.2f} req/s")
    print(f"Yearly storage  : {cap.yearly_storage_gib:.2f} GiB")
    print(f"Peak egress     : {cap.peak_egress_mbps:.2f} Mbps")
    print(f"Stateless nodes : {cap.recommended_workers} workers (N+1)")
