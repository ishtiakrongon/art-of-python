"""Pytest verification suite for Book 3, Chapter 1."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH01_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH01_DIR / "project"
EXAMPLES_DIR = CH01_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


se = load_module(PROJECT_DIR / "system_estimator.py", "b03_c01_estimator")
m1 = load_module(PROJECT_DIR / "m1_hop_budget.py", "b03_c01_m1")
m2 = load_module(PROJECT_DIR / "m2_tail_latency.py", "b03_c01_m2")
m3 = load_module(PROJECT_DIR / "m3_capacity_planner.py", "b03_c01_m3")
ex_hop = load_module(EXAMPLES_DIR / "request_hop_budget.py", "b03_c01_ex_hop")
ex_tail = load_module(
    EXAMPLES_DIR / "tail_latency_math.py", "b03_c01_ex_tail"
)
ex_cap = load_module(EXAMPLES_DIR / "capacity_envelope.py", "b03_c01_ex_cap")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "stateful_node_bug.py", "b03_c01_ex_bug"
)


def test_latency_hop_validation_guards() -> None:
    with pytest.raises(ValueError, match="blank"):
        se.LatencyHop("  ", se.FailureDomain.EDGE, 1.0, 2.0)
    with pytest.raises(ValueError, match="non-negative"):
        se.LatencyHop("DB", se.FailureDomain.STATEFUL_DATA, -1.0, 5.0)
    with pytest.raises(ValueError, match="p99_ms"):
        se.LatencyHop("DB", se.FailureDomain.STATEFUL_DATA, 10.0, 5.0)


def test_hop_budget_separates_cold_and_warm_paths() -> None:
    hops = [
        se.LatencyHop("DNS", se.FailureDomain.EDGE, 18.0, 40.0, True),
        se.LatencyHop("TCP+TLS", se.FailureDomain.EDGE, 26.0, 55.0, True),
        se.LatencyHop("API", se.FailureDomain.STATELESS_APP, 4.5, 12.0),
        se.LatencyHop("DB", se.FailureDomain.STATEFUL_DATA, 3.0, 15.0),
    ]
    summary = se.evaluate_hop_budget(hops)
    assert summary.cold_p50_ms == 51.5
    assert summary.warm_p50_ms == 7.5
    assert summary.warm_p99_sum_ms == 27.0
    assert se.FailureDomain.STATEFUL_DATA in summary.distinct_failure_domains


def test_tail_amplification_and_percentiles() -> None:
    # 1 - (1 - 0.01)^100 = 0.633967...
    prob_100 = se.tail_amplification_prob(0.01, 100)
    assert abs(prob_100 - 0.6340) < 0.001

    risk_ok = se.evaluate_tail_risk(fanout_calls=2)
    assert not risk_ok.exceeds_sla_budget
    risk_bad = se.evaluate_tail_risk(fanout_calls=12)
    assert risk_bad.exceeds_sla_budget

    samples = [float(x) for x in range(1, 101)]
    assert se.percentile(samples, 50) == 50.0
    assert se.percentile(samples, 95) == 95.0
    assert se.percentile(samples, 99) == 99.0


def test_capacity_estimation_and_architecture_report() -> None:
    profile = se.TrafficProfile(
        daily_active_users=250_000,
        requests_per_user_day=40,
        write_ratio=0.10,
        bytes_per_write=512,
        avg_response_bytes=4_096,
    )
    cap = se.estimate_capacity(profile)
    # 10,000,000 req/day / 86,400 = 115.74 QPS, 3x peak = 347.22 QPS
    assert cap.avg_qps == 115.74
    assert cap.peak_qps == 347.22
    assert cap.yearly_storage_gib == 174.05
    assert cap.peak_egress_mbps == 11.38
    assert cap.recommended_workers == 4

    report = se.evaluate_architecture(
        "Monolith",
        [se.LatencyHop("API", se.FailureDomain.STATELESS_APP, 5.0, 15.0)],
        fanout_calls=2,
        profile=profile,
    )
    rendered = se.format_report(report)
    assert "=== Monolith ===" in rendered
    assert "[OK]" in rendered


def test_examples_and_milestones() -> None:
    cold = ex_hop.total_latency_ms(ex_hop.REQUEST_HOPS, warm_connection=False)
    warm = ex_hop.total_latency_ms(ex_hop.REQUEST_HOPS, warm_connection=True)
    assert cold == 53.0
    assert warm == 9.0

    assert abs(ex_tail.tail_amplification(0.01, 10) - 0.0956) < 0.001
    assert (
        ex_tail.nearest_rank_percentile([10.0, 20.0, 30.0, 90.0], 75) == 30.0
    )

    est = ex_cap.estimate_envelope(250_000, 40, 0.10, 512, 4_096)
    assert est.avg_qps == 115.74
    assert est.peak_qps == 347.22

    s1 = m1.evaluate_hop_budget(
        [m1.LatencyHop("API", m1.FailureDomain.STATELESS_APP, 3.0, 9.0)]
    )
    assert s1.warm_p50_ms == 3.0
    assert m2.evaluate_tail_risk(12).exceeds_sla_budget
    c3 = m3.estimate_capacity(
        m3.TrafficProfile(100_000, 20, 0.05, 256, 2_048)
    )
    assert c3.recommended_workers >= 2


def test_debugging_lab_stateful_session_breaks_behind_load_balancer() -> None:
    with pytest.raises(AssertionError, match="Stateful session bug"):
        ex_bug.trigger_bug()
