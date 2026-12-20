"""Back-of-the-envelope QPS, storage, and egress bandwidth estimator."""

from __future__ import annotations

from dataclasses import dataclass

SECONDS_PER_DAY = 86_400
BYTES_PER_GIB = 1024**3


@dataclass(frozen=True, slots=True)
class EnvelopeResult:
    avg_qps: float
    peak_qps: float
    yearly_storage_gib: float
    peak_egress_mbps: float


def estimate_envelope(
    daily_active_users: int,
    requests_per_user_day: int,
    write_ratio: float,
    bytes_per_record: int,
    avg_response_bytes: int,
    peak_multiplier: float = 3.0,
) -> EnvelopeResult:
    """Estimate QPS, yearly storage (GiB), and peak network egress (Mbps)."""
    total_daily_reqs = daily_active_users * requests_per_user_day
    avg_qps = total_daily_reqs / SECONDS_PER_DAY
    peak_qps = avg_qps * peak_multiplier

    daily_writes = total_daily_reqs * write_ratio
    yearly_bytes = daily_writes * bytes_per_record * 365
    yearly_gib = yearly_bytes / BYTES_PER_GIB

    peak_bytes_per_sec = peak_qps * avg_response_bytes
    peak_mbps = (peak_bytes_per_sec * 8) / 1_000_000

    return EnvelopeResult(
        avg_qps=round(avg_qps, 2),
        peak_qps=round(peak_qps, 2),
        yearly_storage_gib=round(yearly_gib, 2),
        peak_egress_mbps=round(peak_mbps, 2),
    )


if __name__ == "__main__":
    est = estimate_envelope(
        daily_active_users=250_000,
        requests_per_user_day=40,
        write_ratio=0.10,
        bytes_per_record=512,
        avg_response_bytes=4_096,
    )
    print(f"Average QPS      : {est.avg_qps:.2f} req/s")
    print(f"Peak QPS (3x)    : {est.peak_qps:.2f} req/s")
    print(f"Yearly storage   : {est.yearly_storage_gib:.2f} GiB")
    print(f"Peak egress      : {est.peak_egress_mbps:.2f} Mbps")
