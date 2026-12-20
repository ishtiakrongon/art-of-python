"""Pytest verification suite for Book 3, Chapter 7."""

from __future__ import annotations

import importlib.util
import random
import sys
from pathlib import Path

import pytest

CH07_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH07_DIR / "project"
EXAMPLES_DIR = CH07_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rg = load_module(PROJECT_DIR / "resilience_guard.py", "b03_c07_resilience")
m1 = load_module(PROJECT_DIR / "m1_idempotency_store.py", "b03_c07_m1")
m2 = load_module(PROJECT_DIR / "m2_token_bucket.py", "b03_c07_m2")
m3 = load_module(PROJECT_DIR / "m3_resilient_api.py", "b03_c07_m3")
ex_fp = load_module(
    EXAMPLES_DIR / "idempotency_fingerprint.py", "b03_c07_ex_fp"
)
ex_retry = load_module(
    EXAMPLES_DIR / "exponential_backoff_jitter.py", "b03_c07_ex_retry"
)
ex_cmp = load_module(
    EXAMPLES_DIR / "sliding_window_vs_bucket.py", "b03_c07_ex_cmp"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "duplicate_retry_bug.py", "b03_c07_ex_bug"
)


def test_idempotency_replay_conflict_and_ttl_expiry() -> None:
    now = 100.0
    app = rg.ResilientBookingApp(
        capacity=10, refill_per_sec=1.0, ttl_seconds=60.0, clock=lambda: now
    )
    req = {"room_id": "rm-301", "guest_name": "Aoi", "nights": 2}

    st1, hdrs1, b1 = rg.call_wsgi(
        app, client_id="c1", idempotency_key="k1", payload=req
    )
    assert st1 == "201 Created"
    assert hdrs1["Idempotency-Replayed"] == "false"
    assert hdrs1["Location"] == "/bookings/bk-0001"

    # Identical retry (with reordered keys!) replays without duplicate booking
    st2, hdrs2, b2 = rg.call_wsgi(
        app,
        client_id="c1",
        idempotency_key="k1",
        payload={"nights": 2, "guest_name": "Aoi", "room_id": "rm-301"},
    )
    assert st2 == "201 Created"
    assert hdrs2["Idempotency-Replayed"] == "true"
    assert b2 == b1
    assert app.booking_count == 1

    # Different payload under same key -> 409 Conflict
    st3, hdrs3, b3 = rg.call_wsgi(
        app,
        client_id="c1",
        idempotency_key="k1",
        payload={**req, "nights": 4},
    )
    assert st3 == "409 Conflict"
    assert hdrs3["Content-Type"].startswith("application/problem+json")
    assert b3["title"] == "Idempotency Key Conflict"
    assert app.booking_count == 1

    # After TTL expires, key may create a fresh booking
    now = 165.0
    st4, hdrs4, b4 = rg.call_wsgi(
        app, client_id="c1", idempotency_key="k1", payload=req
    )
    assert st4 == "201 Created"
    assert hdrs4["Idempotency-Replayed"] == "false"
    assert b4["id"] == "bk-0002"


def test_token_bucket_burst_429_and_refill_recovery() -> None:
    now = 0.0
    app = rg.ResilientBookingApp(
        capacity=2, refill_per_sec=0.5, clock=lambda: now
    )
    req = {"room_id": "rm-301", "guest_name": "Aoi", "nights": 1}

    st1, h1, _ = rg.call_wsgi(
        app, client_id="bot", idempotency_key="k1", payload=req
    )
    st2, h2, _ = rg.call_wsgi(
        app, client_id="bot", idempotency_key="k2", payload=req
    )
    assert st1 == "201 Created" and h1["RateLimit-Remaining"] == "1"
    assert st2 == "201 Created" and h2["RateLimit-Remaining"] == "0"

    # 3rd immediate call -> 429 with Retry-After=2 (1 token / 0.5 per sec)
    st3, h3, body3 = rg.call_wsgi(
        app, client_id="bot", idempotency_key="k3", payload=req
    )
    assert st3 == "429 Too Many Requests"
    assert h3["Retry-After"] == "2"
    assert body3["status"] == 429

    # Advance clock by 2.0s -> 1 token refilled -> allowed!
    now = 2.0
    st4, _, _ = rg.call_wsgi(
        app, client_id="bot", idempotency_key="k3", payload=req
    )
    assert st4 == "201 Created"


def test_examples_and_milestones() -> None:
    assert ex_fp.request_fingerprint(
        "POST", "/bookings", {"a": 1, "b": 2}
    ) == ex_fp.request_fingerprint("POST", "/bookings", {"b": 2, "a": 1})

    seq = iter(
        [
            ex_retry.SimulatedReply(503, {}),
            ex_retry.SimulatedReply(429, {}, retry_after=1.25),
            ex_retry.SimulatedReply(201, {"id": "bk-1"}),
        ]
    )
    reply, waits = ex_retry.call_with_retries(
        lambda: next(seq), rng=random.Random(7)
    )
    assert reply.status == 201
    assert len(waits) == 2 and waits[1] == 1.25

    # Non-retryable 422 stops immediately with 0 waits
    bad_reply, bad_waits = ex_retry.call_with_retries(
        lambda: ex_retry.SimulatedReply(422, {"error": "bad"})
    )
    assert bad_reply.status == 422 and bad_waits == []

    t = 0.0
    sw = ex_cmp.SlidingWindowLogLimiter(
        max_requests=2, window_seconds=10.0, clock=lambda: t
    )
    assert [sw.allow("c"), sw.allow("c"), sw.allow("c")] == [
        True,
        True,
        False,
    ]

    store = m1.IdempotencyStore(ttl_seconds=60.0, clock=lambda: 10.0)
    h = m1.compute_request_hash("POST", "/b", {"x": 1})
    store.save("k", h, status=201, body={"id": "bk-1"})
    assert store.lookup("k", h) is not None
    with pytest.raises(m1.IdempotencyConflictError):
        store.lookup("k", "other-hash")

    lim = m2.TokenBucketLimiter(
        capacity=1, refill_per_sec=1.0, clock=lambda: 0.0
    )
    assert lim.consume("c").allowed is True
    assert lim.consume("c").allowed is False

    svc = m3.ResilientBookingService(capacity=2, clock=lambda: 0.0)
    r = svc.create_booking(
        client_id="c",
        idempotency_key="k",
        payload={"room_id": "rm-1", "guest_name": "Aoi", "nights": 1},
    )
    assert r.status == 201


def test_debugging_lab_duplicate_retry_and_missing_hash_check() -> None:
    with pytest.raises(AssertionError, match="Retry double-booked"):
        ex_bug.trigger_bug()
