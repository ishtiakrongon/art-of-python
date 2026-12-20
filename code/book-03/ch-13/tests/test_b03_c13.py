"""Pytest verification suite for Book 3, Chapter 13."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

CH13_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH13_DIR / "project"
EXAMPLES_DIR = CH13_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


agg = load_module(PROJECT_DIR / "async_aggregator.py", "b03_c13_aggregator")
m1 = load_module(PROJECT_DIR / "m1_async_tasks.py", "b03_c13_m1")
m2 = load_module(PROJECT_DIR / "m2_semaphore_backpressure.py", "b03_c13_m2")
m3 = load_module(PROJECT_DIR / "m3_timeouts_and_isolation.py", "b03_c13_m3")
ex_loop = load_module(
    EXAMPLES_DIR / "cooperative_event_loop.py", "b03_c13_ex_loop"
)
ex_sem = load_module(
    EXAMPLES_DIR / "bounded_semaphore_timeout.py", "b03_c13_ex_sem"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "blocking_event_loop_bug.py", "b03_c13_ex_bug"
)


def test_aggregator_enforces_concurrency_cap_and_isolates_failures() -> None:
    specs = [
        agg.PartnerSpec("P1", latency_s=0.010, quoted_yen=18_500),
        agg.PartnerSpec("P2", latency_s=0.010, quoted_yen=17_200),
        agg.PartnerSpec("P3", latency_s=0.010, quoted_yen=19_000),
        agg.PartnerSpec("Slow", latency_s=0.080, quoted_yen=15_000),
        agg.PartnerSpec(
            "Broken", latency_s=0.005, quoted_yen=14_000, should_fail=True
        ),
    ]
    worker = agg.PartnerFeedAggregator(
        max_concurrency=2, per_partner_timeout_s=0.035
    )
    report = asyncio.run(worker.aggregate("deluxe-twin", specs))

    assert report.peak_concurrency <= 2
    assert report.best_partner == "P2"
    assert report.best_rate_yen == 17_200
    assert report.persisted_count == 3

    by_name = {o.partner: o for o in report.outcomes}
    assert by_name["Slow"].status is agg.FetchStatus.TIMEOUT
    assert by_name["Broken"].status is agg.FetchStatus.ERROR


def test_cancellation_propagates_cleanly_without_being_swallowed() -> None:
    specs = [agg.PartnerSpec("LongTask", latency_s=0.50, quoted_yen=18_000)]
    worker = agg.PartnerFeedAggregator(
        max_concurrency=1, per_partner_timeout_s=1.0
    )

    async def cancel_mid_flight() -> None:
        task = asyncio.create_task(worker.aggregate("suite", specs))
        await asyncio.sleep(0.01)
        task.cancel()
        await task

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(cancel_mid_flight())


def test_invalid_aggregator_configuration_rejected() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        agg.PartnerFeedAggregator(max_concurrency=0)
    with pytest.raises(ValueError, match="positive"):
        agg.PartnerFeedAggregator(per_partner_timeout_s=0.0)


def test_examples_and_milestones() -> None:
    ex_rates = asyncio.run(ex_loop.collect_rates_concurrently())
    assert len(ex_rates) == 3

    ok_rows, saved = asyncio.run(ex_sem.run_pipeline())
    assert len(ok_rows) == 2
    assert saved == 2

    q1 = asyncio.run(
        m1.fetch_all_quotes(
            m1.FakePartnerClient(),
            [m1.PartnerSpec("A", 0.005, 10_000)],
            "standard",
        )
    )
    assert q1[0].rate_yen == 10_000

    fetcher2 = m2.BoundedFeedFetcher(max_concurrency=2)
    q2 = asyncio.run(
        fetcher2.fetch_all(
            [m2.PartnerSpec(f"P{i}", 0.008, 12_000 + i) for i in range(5)],
            "twin",
        )
    )
    assert len(q2) == 5
    assert fetcher2.tracker.peak <= 2

    rows3 = m3.persist_quotes_sync("twin", [("B", 15_000), ("A", 14_000)])
    assert rows3[0] == ("A", "twin", 14_000)


def test_debugging_lab_blocking_loop_and_unbounded_storm() -> None:
    with pytest.raises(AssertionError, match="Event loop starved"):
        ex_bug.trigger_blocking_loop_bug()
    with pytest.raises(AssertionError, match="Unbounded task storm"):
        ex_bug.trigger_unbounded_storm_bug()
