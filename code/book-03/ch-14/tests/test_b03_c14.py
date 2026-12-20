"""Pytest verification suite for Book 3, Chapter 14."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

import pytest

CH14_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH14_DIR / "project"
EXAMPLES_DIR = CH14_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


kit = load_module(PROJECT_DIR / "observability_kit.py", "b03_c14_kit")
m1 = load_module(PROJECT_DIR / "m1_typed_config.py", "b03_c14_m1")
m2 = load_module(PROJECT_DIR / "m2_ttl_lru_cache.py", "b03_c14_m2")
m3 = load_module(PROJECT_DIR / "m3_telemetry_and_health.py", "b03_c14_m3")
ex_cfg = load_module(
    EXAMPLES_DIR / "typed_config_redaction.py", "b03_c14_ex_cfg"
)
ex_lru = load_module(EXAMPLES_DIR / "cache_aside_lru.py", "b03_c14_ex_lru")
ex_log = load_module(
    EXAMPLES_DIR / "structured_logging_metrics.py", "b03_c14_ex_log"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "stale_cache_and_secret_leak_bug.py",
    "b03_c14_ex_bug",
)


def test_typed_config_validation_and_secret_redaction() -> None:
    secret = "super-sensitive-signing-secret-2026"
    cfg = kit.AppConfig.from_env(
        {
            "OPS_ENV": "production",
            "OPS_CACHE_MAX_SIZE": "8",
            "OPS_CACHE_TTL_S": "15",
            "OPS_SIGNING_SECRET": secret,
        }
    )
    assert secret not in repr(cfg)
    assert "***REDACTED***" in repr(cfg)
    assert cfg.safe_dict()["signing_secret"] == "***REDACTED***"

    with pytest.raises(ValueError, match="at least 16"):
        kit.AppConfig.from_env({"OPS_SIGNING_SECRET": "too-short"})
    with pytest.raises(ValueError, match="Invalid OPS_ENV"):
        kit.AppConfig.from_env(
            {"OPS_ENV": "qa", "OPS_SIGNING_SECRET": secret}
        )


def test_ttl_lru_eviction_and_expiry() -> None:
    now = [500.0]
    cache = kit.TtlLruCache(max_size=2, ttl_s=10.0, clock=lambda: now[0])
    cache.set("a", 1)
    cache.set("b", 2)
    # Touch "a" so "b" becomes least recently used
    assert cache.get("a") == 1
    cache.set("c", 3)
    assert cache.get("b") is None
    assert cache.get("c") == 3
    assert cache.stats().evictions == 1

    # Advance clock past TTL -> "a" expires cleanly
    now[0] += 10.0
    assert cache.get("a") is None


def test_instrumented_service_cache_aside_logs_metrics_and_probes() -> None:
    cfg = kit.AppConfig.from_env(
        {
            "OPS_ENV": "production",
            "OPS_CACHE_MAX_SIZE": "4",
            "OPS_CACHE_TTL_S": "30",
            "OPS_SIGNING_SECRET": "secret-key-must-never-leak-2026",
        }
    )
    now = [100.0]
    conn = sqlite3.connect(":memory:")
    svc = kit.InstrumentedRoomService(conn, cfg, clock=lambda: now[0])

    # Boot log must never contain raw secret
    assert "secret-key-must-never-leak-2026" not in svc.logs.lines[0]
    assert "***REDACTED***" in svc.logs.lines[0]

    svc.upsert_room("301", "Kyoto Twin", 18_500, request_id="req-1")
    r1 = svc.get_room("301", request_id="req-2")
    r2 = svc.get_room("301", request_id="req-3")
    assert r1 == {"room_id": "301", "name": "Kyoto Twin", "rate_yen": 18_500}
    assert r2 == r1

    # Update DB -> explicit invalidation prevents stale read
    svc.upsert_room("301", "Kyoto Twin", 22_000, request_id="req-4")
    r3 = svc.get_room("301", request_id="req-5")
    assert r3 is not None and r3["rate_yen"] == 22_000

    counters = svc.metrics.snapshot()["counters"]
    assert counters["cache_hits_total"] == 1
    assert counters["cache_misses_total"] == 2
    assert counters["cache_invalidations_total"] == 1

    last_log = json.loads(svc.logs.lines[-1])
    assert last_log["request_id"] == "req-5"
    assert last_log["source"] == "sqlite"

    assert svc.health.liveness().status_code == 200
    assert svc.health.readiness(conn).status_code == 200

    # Closing SQLite causes /readyz to degrade to 503 while /healthz stays 200
    conn.close()
    assert svc.health.liveness().status_code == 200
    assert svc.health.readiness(conn).status_code == 503


def test_examples_and_milestones() -> None:
    c = ex_cfg.ServiceConfig.from_env(
        {"APP_SIGNING_SECRET": "example-secret-123456"}
    )
    assert "example-secret-123456" not in repr(c)

    lru = ex_lru.TtlLruCache(max_size=1, ttl_s=10.0, clock=lambda: 1.0)
    lru.set("k1", 10)
    assert lru.get("k1") == 10

    line = ex_log.format_json_log(
        "info", "test", request_id="r1", fields={"token": "raw-secret"}
    )
    assert "raw-secret" not in line

    c1 = m1.AppConfig.from_env({"OPS_SIGNING_SECRET": "m1-secret-key-12345"})
    assert c1.safe_dict()["signing_secret"] == "***REDACTED***"

    conn2 = sqlite3.connect(":memory:")
    try:
        cat2 = m2.RoomCatalogService(
            conn2, m2.TtlLruCache(max_size=2, ttl_s=10.0, clock=lambda: 1.0)
        )
        cat2.upsert_room("101", "Standard", 12_000)
        assert cat2.get_room("101")["rate_yen"] == 12_000
        assert m3.HealthProbe().readiness(conn2).ok is True
    finally:
        conn2.close()


def test_debugging_lab_stale_cache_and_secret_leak() -> None:
    with pytest.raises(AssertionError, match="Stale cache served"):
        ex_bug.trigger_stale_cache_bug()
    with pytest.raises(AssertionError, match="Secret leaked to logs"):
        ex_bug.trigger_secret_leak_bug()
