"""Comprehensive end-to-end pytest suite for Book 3, Chapter 15 Capstone."""

from __future__ import annotations

import contextlib
import importlib.util
import sys
from pathlib import Path

import pytest

CH15_DIR = Path(__file__).resolve().parent.parent
PKG_DIR = CH15_DIR / "project" / "ops_service"
ERRORS_DIR = CH15_DIR / "examples" / "errors"


def load_package(pkg_dir: Path, pkg_name: str):
    spec = importlib.util.spec_from_file_location(
        pkg_name,
        pkg_dir / "__init__.py",
        submodule_search_locations=[str(pkg_dir)],
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[pkg_name] = module
    spec.loader.exec_module(module)
    return module


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ops = load_package(PKG_DIR, "b03_c15_ops_service")
ex_bug = load_module(
    ERRORS_DIR / "rollback_cache_drift_bug.py", "b03_c15_ex_bug"
)


def _make_seeded_app(
    *,
    rate_limit_capacity: int = 30,
    rate_limit_refill_per_s: float = 5.0,
):
    epoch = [1_750_000_000]
    mono = [1000.0]
    cfg = ops.OpsConfig(
        env="production",
        db_path=":memory:",
        signing_secret="capstone-test-secret-key-2026!!",
        rate_limit_capacity=rate_limit_capacity,
        rate_limit_refill_per_s=rate_limit_refill_per_s,
    )
    app = ops.create_app(
        cfg,
        epoch_clock=lambda: epoch[0],
        monotonic_clock=lambda: mono[0],
    )
    app.service.register_user(
        "guest_hana", "hana@hotel.jp", ops.Role.GUEST, "Sakura2026!"
    )
    app.service.register_user(
        "guest_kenji", "kenji@hotel.jp", ops.Role.GUEST, "Bamboo2026!"
    )
    app.service.register_user(
        "staff_mei", "mei@hotel.jp", ops.Role.STAFF, "FrontDesk#9"
    )
    app.service.seed_room("301", "Kyoto Twin", 18_500)
    app.service.seed_room("402", "Arashiyama Suite", 32_000)
    return app, epoch, mono


def _login(app, email: str, password: str) -> str:
    resp = app.dispatch(
        "POST",
        "/v1/auth/login",
        json_body={"email": email, "password": password},
    )
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def test_migrations_are_idempotent_and_config_redacts_secret() -> None:
    app, _, _ = _make_seeded_app()
    try:
        # Running migrations a second time applies 0 new versions
        assert ops.apply_migrations(app.conn) == []
        assert "capstone-test-secret-key-2026!!" not in repr(app.config)
        assert "***REDACTED***" in app.logs.lines[0]
    finally:
        app.close()


def test_http_crud_patch_rfc9457_and_cache_invalidation() -> None:
    app, _, _ = _make_seeded_app()
    try:
        hana_tok = _login(app, "hana@hotel.jp", "Sakura2026!")
        staff_tok = _login(app, "mei@hotel.jp", "FrontDesk#9")

        # Room cache miss -> hit -> staff PATCH -> invalidated -> fresh read
        r1 = app.dispatch(
            "GET", "/v1/rooms/301", headers={"X-Request-ID": "r1"}
        )
        r2 = app.dispatch("GET", "/v1/rooms/301")
        assert r1.status_code == 200
        assert r1.headers["X-Request-ID"] == "r1"
        assert r2.json()["rate_yen"] == 18_500
        assert (
            app.metrics.snapshot()["counters"]["room_cache_hits_total"] == 1
        )

        # Guest forbidden from updating room rate -> RFC 9457 403
        deny_room = app.dispatch(
            "PATCH",
            "/v1/rooms/301",
            headers={"Authorization": f"Bearer {hana_tok}"},
            json_body={"rate_yen": 1_000},
        )
        assert deny_room.status_code == 403
        assert "application/problem+json" in deny_room.headers["Content-Type"]

        # Staff updates rate -> SQLite commits, cache invalidates
        ok_room = app.dispatch(
            "PATCH",
            "/v1/rooms/301",
            headers={"Authorization": f"Bearer {staff_tok}"},
            json_body={"rate_yen": 22_000},
        )
        assert ok_room.status_code == 200
        assert (
            app.dispatch("GET", "/v1/rooms/301").json()["rate_yen"] == 22_000
        )

        # Invalid dates -> RFC 9457 422
        bad = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {hana_tok}"},
            json_body={
                "room_id": "301",
                "check_in": "2026-08-10",
                "check_out": "2026-08-09",
            },
        )
        assert bad.status_code == 422
        assert bad.json()["title"] == "Validation Error"

        # Create -> GET -> PATCH -> DELETE lifecycle
        created = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {hana_tok}"},
            json_body={
                "room_id": "301",
                "check_in": "2026-08-10",
                "check_out": "2026-08-12",
                "notes": "Quiet floor",
            },
        )
        assert created.status_code == 201
        bk_id = str(created.json()["booking_id"])

        patched = app.dispatch(
            "PATCH",
            f"/v1/bookings/{bk_id}",
            headers={"Authorization": f"Bearer {hana_tok}"},
            json_body={"notes": "Extra pillow", "status": "cancelled"},
        )
        assert patched.status_code == 200
        assert patched.json()["status"] == "cancelled"
        assert patched.json()["notes"] == "Extra pillow"

        deleted = app.dispatch(
            "DELETE",
            f"/v1/bookings/{bk_id}",
            headers={"Authorization": f"Bearer {hana_tok}"},
        )
        assert deleted.status_code == 204
        assert (
            app.dispatch(
                "GET",
                f"/v1/bookings/{bk_id}",
                headers={"Authorization": f"Bearer {hana_tok}"},
            ).status_code
            == 404
        )
    finally:
        app.close()


def test_idempotency_replay_conflict_and_double_booking_rollback() -> None:
    app, _, _ = _make_seeded_app()
    try:
        hana_tok = _login(app, "hana@hotel.jp", "Sakura2026!")
        kenji_tok = _login(app, "kenji@hotel.jp", "Bamboo2026!")

        body = {
            "room_id": "301",
            "check_in": "2026-09-01",
            "check_out": "2026-09-04",
            "notes": "Anniversary",
        }
        r1 = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={
                "Authorization": f"Bearer {hana_tok}",
                "Idempotency-Key": "idem-001",
            },
            json_body=body,
        )
        r2 = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={
                "Authorization": f"Bearer {hana_tok}",
                "Idempotency-Key": "idem-001",
            },
            json_body=body,
        )
        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["booking_id"] == r2.json()["booking_id"]
        assert r1.headers["X-Idempotent-Replay"] == "false"
        assert r2.headers["X-Idempotent-Replay"] == "true"

        # Same Idempotency-Key with modified payload -> 409 Conflict
        mismatch = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={
                "Authorization": f"Bearer {hana_tok}",
                "Idempotency-Key": "idem-001",
            },
            json_body={**body, "room_id": "402"},
        )
        assert mismatch.status_code == 409

        # Overlapping booking for room 301 -> 409 Conflict + zero partial rows
        overlap = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {kenji_tok}"},
            json_body={
                "room_id": "301",
                "check_in": "2026-09-03",
                "check_out": "2026-09-06",
            },
        )
        assert overlap.status_code == 409
        count = app.conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[
            0
        ]
        assert count == 1
    finally:
        app.close()


def test_rbac_idor_matrix_and_cursor_pagination() -> None:
    app, _, _ = _make_seeded_app()
    try:
        hana_tok = _login(app, "hana@hotel.jp", "Sakura2026!")
        kenji_tok = _login(app, "kenji@hotel.jp", "Bamboo2026!")
        staff_tok = _login(app, "mei@hotel.jp", "FrontDesk#9")

        # Create 3 non-overlapping bookings (2 for Hana, 1 for Kenji)
        b1 = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {hana_tok}"},
            json_body={
                "room_id": "301",
                "check_in": "2026-10-01",
                "check_out": "2026-10-02",
            },
        ).json()["booking_id"]
        app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {hana_tok}"},
            json_body={
                "room_id": "301",
                "check_in": "2026-10-05",
                "check_out": "2026-10-06",
            },
        )
        app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {kenji_tok}"},
            json_body={
                "room_id": "402",
                "check_in": "2026-10-01",
                "check_out": "2026-10-03",
            },
        )

        # IDOR blocked: Kenji cannot read, patch, or delete Hana's booking
        assert (
            app.dispatch(
                "GET",
                f"/v1/bookings/{b1}",
                headers={"Authorization": f"Bearer {kenji_tok}"},
            ).status_code
            == 403
        )
        assert (
            app.dispatch(
                "PATCH",
                f"/v1/bookings/{b1}",
                headers={"Authorization": f"Bearer {kenji_tok}"},
                json_body={"status": "cancelled"},
            ).status_code
            == 403
        )
        assert (
            app.dispatch(
                "DELETE",
                f"/v1/bookings/{b1}",
                headers={"Authorization": f"Bearer {kenji_tok}"},
            ).status_code
            == 403
        )

        # Staff can list all 3 bookings with cursor pagination (limit=2)
        p1 = app.dispatch(
            "GET",
            "/v1/bookings",
            query_string="limit=2",
            headers={"Authorization": f"Bearer {staff_tok}"},
        )
        assert p1.status_code == 200
        items_1 = p1.json()["items"]
        cursor = p1.json()["next_cursor"]
        assert isinstance(items_1, list) and len(items_1) == 2
        assert isinstance(cursor, str)

        p2 = app.dispatch(
            "GET",
            "/v1/bookings",
            query_string=f"limit=2&cursor={cursor}",
            headers={"Authorization": f"Bearer {staff_tok}"},
        )
        items_2 = p2.json()["items"]
        assert isinstance(items_2, list) and len(items_2) == 1
        assert p2.json()["next_cursor"] is None

        # Guest listing only sees own bookings (2, never Kenji's)
        hana_list = app.dispatch(
            "GET",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {hana_tok}"},
        )
        assert len(hana_list.json()["items"]) == 2
    finally:
        app.close()


def test_rate_limit_429_and_health_vs_ready_probes() -> None:
    app, _, mono = _make_seeded_app(
        rate_limit_capacity=2, rate_limit_refill_per_s=1.0
    )
    try:
        assert app.dispatch("GET", "/v1/rooms").status_code == 200
        assert app.dispatch("GET", "/v1/rooms").status_code == 200

        throttled = app.dispatch("GET", "/v1/rooms")
        assert throttled.status_code == 429
        assert "Retry-After" in throttled.headers
        assert "application/problem+json" in throttled.headers["Content-Type"]

        # Probes bypass rate limiter!
        assert app.dispatch("GET", "/healthz").status_code == 200
        assert app.dispatch("GET", "/readyz").status_code == 200

        # Refill bucket by advancing monotonic clock
        mono[0] += 1.0
        assert app.dispatch("GET", "/v1/rooms").status_code == 200

        # Closing SQLite makes /readyz return 503 while /healthz stays 200
        app.close()
        assert app.dispatch("GET", "/healthz").status_code == 200
        assert app.dispatch("GET", "/readyz").status_code == 503
    finally:
        with contextlib.suppress(Exception):
            app.close()


def test_debugging_lab_rollback_cache_drift() -> None:
    with pytest.raises(AssertionError, match="Rollback cache drift"):
        ex_bug.trigger_rollback_cache_drift_bug()
