"""Pytest verification suite for Book 2, Chapter 11."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH11_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH11_DIR / "project"
EXAMPLES_DIR = CH11_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


pc = load_module(PROJECT_DIR / "proxy_chain.py", "b02_c11_proxy_chain")
m1 = load_module(PROJECT_DIR / "m1_catalog_and_cache_proxy.py", "b02_c11_m1")
m2 = load_module(PROJECT_DIR / "m2_protection_and_logging.py", "b02_c11_m2")
m3 = load_module(PROJECT_DIR / "m3_filter_chain.py", "b02_c11_m3")
ex_dec = load_module(
    EXAMPLES_DIR / "python_vs_gof_decorator.py", "b02_c11_ex_dec"
)
ex_proxy = load_module(
    EXAMPLES_DIR / "proxy_gatekeeper.py", "b02_c11_ex_proxy"
)
ex_chain = load_module(
    EXAMPLES_DIR / "chain_of_responsibility.py", "b02_c11_ex_chain"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "decorator_traps_bug.py", "b02_c11_ex_bug"
)


def test_caching_proxy_hits_misses_and_backend_isolation() -> None:
    source = pc.SlowCatalogSource(
        {"TEA-01": pc.CatalogItem("TEA-01", "Matcha", 2400)}
    )
    proxy = pc.CachingCatalogProxy(source)

    first = proxy.fetch("TEA-01")
    second = proxy.fetch("TEA-01")
    assert first == second
    assert proxy.misses == 1
    assert proxy.hits == 1
    assert source.backend_calls == 1

    with pytest.raises(KeyError, match="Unknown SKU"):
        proxy.fetch("NOPE-99")
    assert proxy.misses == 2
    assert source.backend_calls == 2


def test_role_protection_proxy_blocks_unauthorized_before_cache() -> None:
    source = pc.SlowCatalogSource(
        {"TEA-01": pc.CatalogItem("TEA-01", "Matcha", 2400)}
    )
    cache = pc.CachingCatalogProxy(source)
    guest_proxy = pc.RoleProtectionProxy(
        cache, caller_role="guest", allowed_roles=frozenset({"staff"})
    )
    with pytest.raises(PermissionError, match="not authorized"):
        guest_proxy.fetch("TEA-01")
    assert source.backend_calls == 0
    assert cache.misses == 0


def test_full_pipeline_filters_and_caches_requests() -> None:
    audit_log: list[str] = []
    source = pc.SlowCatalogSource(
        {"TEA-01": pc.CatalogItem("TEA-01", "Matcha Gift Tin", 2400)}
    )
    cache = pc.CachingCatalogProxy(source)
    audited = pc.AuditCatalogDecorator(cache, audit_log)
    pipeline = pc.build_pipeline(
        catalog=audited,
        allowed_roles=frozenset({"staff", "admin"}),
        max_requests=3,
    )

    r_unauth = pipeline.handle(pc.CatalogRequest("g1", "guest", "TEA-01"))
    assert r_unauth.status_code == 403

    r_bad_sku = pipeline.handle(pc.CatalogRequest("d1", "staff", "BAD"))
    assert r_bad_sku.status_code == 400

    r_ok1 = pipeline.handle(pc.CatalogRequest("d1", "staff", "TEA-01"))
    assert r_ok1.status_code == 200
    assert "Matcha Gift Tin" in r_ok1.message

    r_ok2 = pipeline.handle(pc.CatalogRequest("d1", "staff", "TEA-01"))
    assert r_ok2.status_code == 200

    r_limit = pipeline.handle(pc.CatalogRequest("d1", "staff", "TEA-01"))
    assert r_limit.status_code == 429

    assert source.backend_calls == 1
    assert cache.hits == 1
    assert cache.misses == 1
    assert len(audit_log) == 2


def test_pipeline_returns_404_for_missing_valid_sku() -> None:
    source = pc.SlowCatalogSource({})
    pipeline = pc.build_pipeline(
        catalog=pc.CachingCatalogProxy(source),
        allowed_roles=frozenset({"admin"}),
        max_requests=5,
    )
    resp = pipeline.handle(pc.CatalogRequest("a1", "admin", "MISS-99"))
    assert resp.status_code == 404


def test_examples_and_milestones() -> None:
    assert ex_dec.quote_room.__name__ == "quote_room"
    assert ex_dec.quote_room(2, 10_000) == 20_000
    stacked = ex_dec.ConsumptionTaxDecorator(
        ex_dec.MemberDiscountDecorator(
            ex_dec.BaseRoomPricing({"DELUXE": 20_000}), 10
        ),
        10,
    )
    assert stacked.price("DELUXE") == 19_800

    remote = ex_proxy.RemoteRateService({"SUITE": 35_000})
    cached = ex_proxy.CachingRateProxy(remote)
    assert ex_proxy.StaffOnlyRateProxy(cached, "staff").get_rate("SUITE") == (
        35_000
    )
    with pytest.raises(PermissionError):
        ex_proxy.StaffOnlyRateProxy(cached, "guest").get_rate("SUITE")

    chain = ex_chain.TokenAuthFilter(
        {"ok"}, ex_chain.PayloadLimitFilter(100, ex_chain.EchoEndpoint())
    )
    assert (
        chain.handle(ex_chain.IncomingRequest("ok", "/x", 50)).status == 200
    )
    assert (
        chain.handle(ex_chain.IncomingRequest("no", "/x", 50)).status == 401
    )

    assert (
        m1.CachingCatalogProxy(
            m1.SlowCatalogSource({"A-100": m1.CatalogItem("A-100", "A", 100)})
        )
        .fetch("A-100")
        .price_yen
        == 100
    )
    assert (
        m2.AuditCatalogDecorator(
            m2.SlowCatalogSource(
                {"A-100": m2.CatalogItem("A-100", "A", 100)}
            ),
            [],
        )
        .fetch("A-100")
        .name
        == "A"
    )
    assert (
        m3.SkuFormatFilter(m3.OkStubHandler())
        .handle(m3.CatalogRequest("c1", "staff", "TEA-01"))
        .status_code
        == 200
    )


def test_debugging_lab_missing_wraps_and_infinite_recursion() -> None:
    with pytest.raises(AssertionError, match="Metadata clobbered"):
        ex_bug.trigger_missing_wraps_bug()

    with pytest.raises(RecursionError):
        ex_bug.trigger_recursion_bug()
