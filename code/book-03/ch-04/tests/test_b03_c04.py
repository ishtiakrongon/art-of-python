"""Pytest verification suite for Book 3, Chapter 4."""

from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

CH04_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH04_DIR / "project"
EXAMPLES_DIR = CH04_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rh = load_module(PROJECT_DIR / "rest_hotel.py", "b03_c04_rest_hotel")
m1 = load_module(PROJECT_DIR / "m1_room_resources.py", "b03_c04_m1")
m2 = load_module(PROJECT_DIR / "m2_put_vs_patch.py", "b03_c04_m2")
m3 = load_module(PROJECT_DIR / "m3_booking_subresources.py", "b03_c04_m3")
ex_rpc = load_module(
    EXAMPLES_DIR / "rpc_vs_rest_routes.py", "b03_c04_ex_rpc_rest"
)
ex_patch = load_module(
    EXAMPLES_DIR / "merge_patch_rfc7396.py", "b03_c04_ex_merge_patch"
)
ex_rep = load_module(
    EXAMPLES_DIR / "representation_rules.py", "b03_c04_ex_representation"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "put_wipes_fields_bug.py", "b03_c04_ex_bug"
)


def _fixed_clock() -> datetime:
    return datetime(2026, 5, 1, 9, 0, 0, tzinfo=UTC)


def test_room_create_location_and_delete_204() -> None:
    app = rh.HotelRestApp(clock=_fixed_clock)
    status, headers, body = rh.call_wsgi(
        app,
        "POST",
        "/rooms",
        {
            "id": "rm-301",
            "name": "Sakura Suite",
            "floor": 3,
            "nightly_rate_yen": 14000,
            "notes": "Mountain view",
        },
    )
    assert status == "201 Created"
    assert headers["Location"] == "/rooms/rm-301"
    assert body["currency"] == "JPY"
    assert body["nightly_rate_yen"] == 14000

    del_status, _, del_body = rh.call_wsgi(app, "DELETE", "/rooms/rm-301")
    assert del_status == "204 No Content"
    assert del_body is None


def test_put_requires_full_resource_while_patch_merges_and_deletes_null() -> (
    None
):
    app = rh.HotelRestApp(clock=_fixed_clock)
    rh.call_wsgi(
        app,
        "POST",
        "/rooms",
        {
            "id": "rm-301",
            "name": "Sakura Suite",
            "floor": 3,
            "nightly_rate_yen": 14000,
            "notes": "Corner tatami",
        },
    )

    # Partial PUT must fail instead of silently wiping fields
    put_st, _, put_err = rh.call_wsgi(
        app, "PUT", "/rooms/rm-301", {"nightly_rate_yen": 16000}
    )
    assert put_st == "400 Bad Request"
    assert "missing" in put_err["error"]

    # RFC 7396 PATCH preserves omitted fields and removes null optional key
    patch_st, _, patched = rh.call_wsgi(
        app,
        "PATCH",
        "/rooms/rm-301",
        {"nightly_rate_yen": 15500, "notes": None},
    )
    assert patch_st == "200 OK"
    assert patched["name"] == "Sakura Suite"
    assert patched["floor"] == 3
    assert patched["nightly_rate_yen"] == 15500
    assert "notes" not in patched

    # Nulling a required field must be rejected with 422
    bad_patch_st, _, _ = rh.call_wsgi(
        app, "PATCH", "/rooms/rm-301", {"name": None}
    )
    assert bad_patch_st == "422 Unprocessable Content"


def test_booking_subresources_and_409_state_conflicts() -> None:
    app = rh.HotelRestApp(clock=_fixed_clock)
    rh.call_wsgi(
        app,
        "POST",
        "/rooms",
        {
            "id": "rm-301",
            "name": "Sakura Suite",
            "floor": 3,
            "nightly_rate_yen": 14000,
        },
    )

    st, hdrs, booking = rh.call_wsgi(
        app,
        "POST",
        "/rooms/rm-301/bookings",
        {
            "guest_name": "Aoi Tanaka",
            "check_in": "2026-05-10",
            "check_out": "2026-05-13",
        },
    )
    assert st == "201 Created"
    assert hdrs["Location"] == "/rooms/rm-301/bookings/bk-0001"
    assert booking["total_yen"] == 42000
    assert booking["created_at"] == "2026-05-01T09:00:00Z"

    # Overlapping stay -> 409 Conflict
    ov_st, _, _ = rh.call_wsgi(
        app,
        "POST",
        "/rooms/rm-301/bookings",
        {
            "guest_name": "Kenji Sato",
            "check_in": "2026-05-12",
            "check_out": "2026-05-15",
        },
    )
    assert ov_st == "409 Conflict"

    # Deleting room with active booking -> 409 Conflict
    del_st, _, _ = rh.call_wsgi(app, "DELETE", "/rooms/rm-301")
    assert del_st == "409 Conflict"

    # Valid transitions: confirmed -> checked_in -> checked_out
    s1, _, b1 = rh.call_wsgi(
        app,
        "PATCH",
        "/rooms/rm-301/bookings/bk-0001",
        {"status": "checked_in"},
    )
    assert s1 == "200 OK" and b1["status"] == "checked_in"
    s2, _, b2 = rh.call_wsgi(
        app,
        "PATCH",
        "/rooms/rm-301/bookings/bk-0001",
        {"status": "checked_out"},
    )
    assert s2 == "200 OK" and b2["status"] == "checked_out"

    # Cancelling after checkout -> 409 Conflict
    s3, _, _ = rh.call_wsgi(
        app,
        "PATCH",
        "/rooms/rm-301/bookings/bk-0001",
        {"status": "cancelled"},
    )
    assert s3 == "409 Conflict"


def test_examples_and_milestones() -> None:
    lines = ex_rpc.summarize_contract(ex_rpc.REST_RESOURCE_ROUTES)
    assert len(lines) == 5
    merged = ex_patch.apply_merge_patch(
        {"a": 1, "b": {"x": 10, "y": 20}, "notes": "old"},
        {"b": {"y": 99}, "notes": None},
    )
    assert merged == {"a": 1, "b": {"x": 10, "y": 99}}

    rep = ex_rep.BookingRepresentation(
        booking_id="bk-1",
        room_id="rm-1",
        guest_name="Yuki",
        check_in=datetime(2026, 5, 10, tzinfo=UTC).date(),
        check_out=datetime(2026, 5, 11, tzinfo=UTC).date(),
        total_yen=12000,
        created_at=_fixed_clock(),
    )
    assert rep.to_json_dict()["created_at"] == "2026-05-01T09:00:00Z"

    svc1 = m1.RoomResourceService()
    assert (
        svc1.create_room(
            {
                "id": "rm-1",
                "name": "Pine",
                "floor": 1,
                "nightly_rate_yen": 9000,
            }
        ).status
        == 201
    )
    assert svc1.delete_room("rm-1").status == 204

    svc2 = m2.RoomUpdateService()
    svc2.seed(m2.Room("rm-1", "Pine", 1, 9000, "available", "Quiet"))
    assert svc2.put_room("rm-1", {"floor": 2}).status == 400
    p_resp = svc2.patch_room(
        "rm-1", {"notes": None, "nightly_rate_yen": 9500}
    )
    assert p_resp.status == 200 and "notes" not in p_resp.body

    svc3 = m3.BookingSubresourceService({"rm-1": (9000, "available")})
    b_resp = svc3.create_booking(
        "rm-1",
        {
            "guest_name": "Hana",
            "check_in": "2026-06-01",
            "check_out": "2026-06-03",
        },
    )
    assert b_resp.status == 201
    assert (
        svc3.transition_booking("rm-1", "bk-0001", "checked_out").status
        == 409
    )


def test_debugging_lab_put_wipes_omitted_fields() -> None:
    with pytest.raises(AssertionError, match="PUT silently wiped"):
        ex_bug.trigger_bug()
