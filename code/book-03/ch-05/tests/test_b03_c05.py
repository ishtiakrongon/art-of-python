"""Pytest verification suite for Book 3, Chapter 5."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

CH05_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH05_DIR / "project"
EXAMPLES_DIR = CH05_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ac = load_module(PROJECT_DIR / "api_contract.py", "b03_c05_api_contract")
m1 = load_module(PROJECT_DIR / "m1_field_validator.py", "b03_c05_m1")
m2 = load_module(PROJECT_DIR / "m2_problem_details.py", "b03_c05_m2")
m3 = load_module(PROJECT_DIR / "m3_version_deprecation.py", "b03_c05_m3")
ex_strict = load_module(
    EXAMPLES_DIR / "strict_type_boundary.py", "b03_c05_ex_strict"
)
ex_prob = load_module(
    EXAMPLES_DIR / "rfc9457_problem.py", "b03_c05_ex_problem"
)
ex_evol = load_module(
    EXAMPLES_DIR / "additive_evolution.py", "b03_c05_ex_evolution"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "boundary_leak_bug.py", "b03_c05_ex_bug"
)


def test_strict_boundary_rejects_bool_string_and_accumulates_issues() -> None:
    app = ac.ContractBookingApp()
    raw = json.dumps(
        {
            "room_id": "",
            "guest_name": "A",
            "check_in": "2026-05-12",
            "check_out": "2026-05-10",
            "guests": True,
            "loyalty_tier": "platinum",
        }
    ).encode()
    status, headers, body = ac.call_wsgi(app, "POST", "/v2/bookings", raw)
    assert status == "422 Unprocessable Content"
    assert headers["Content-Type"].startswith("application/problem+json")
    assert body["status"] == 422
    assert body["instance"] == "/v2/bookings"
    fields = {item["field"] for item in body["errors"]}
    assert fields == {
        "room_id",
        "guest_name",
        "guests",
        "check_out",
        "loyalty_tier",
    }


def test_malformed_json_domain_conflict_and_sanitized_500() -> None:
    app = ac.ContractBookingApp(error_id_factory=lambda: "err-fixed999")

    # Malformed JSON -> 400 problem+json
    st400, hdrs400, body400 = ac.call_wsgi(
        app, "POST", "/v2/bookings", b'{"room_id": '
    )
    assert st400 == "400 Bad Request"
    assert hdrs400["Content-Type"].startswith("application/problem+json")
    assert body400["type"].endswith("/malformed-json")

    # Domain invariant (room capacity exceeded) -> 409 problem+json
    overcap = json.dumps(
        {
            "room_id": "rm-301",
            "guest_name": "Aoi Tanaka",
            "check_in": "2026-05-10",
            "check_out": "2026-05-12",
            "guests": 4,
        }
    ).encode()
    st409, _, body409 = ac.call_wsgi(app, "POST", "/v2/bookings", overcap)
    assert st409 == "409 Conflict"
    assert "allows at most 2" in body409["detail"]

    # Unexpected internal error -> sanitized 500 (never leaks exception text!)
    st500, hdrs500, body500 = ac.call_wsgi(app, "GET", "/v2/internal-crash")
    assert st500 == "500 Internal Server Error"
    assert hdrs500["Content-Type"].startswith("application/problem+json")
    assert body500["error_id"] == "err-fixed999"
    assert "RuntimeError" not in body500["detail"]
    assert "Traceback" not in json.dumps(body500)
    assert app.logged_errors[0][0] == "err-fixed999"


def test_v1_deprecation_sunset_headers_and_additive_v2_evolution() -> None:
    app = ac.ContractBookingApp()
    payload = json.dumps(
        {
            "room_id": "rm-401",
            "guest_name": "Kenji Sato",
            "check_in": "2026-06-01",
            "check_out": "2026-06-03",
            "guests": 3,
            "loyalty_tier": "gold",
        }
    ).encode()

    st1, hdrs1, body1 = ac.call_wsgi(app, "POST", "/v1/bookings", payload)
    assert st1 == "201 Created"
    assert hdrs1["Deprecation"] == "true"
    assert "Sunset" in hdrs1
    assert 'rel="successor-version"' in hdrs1["Link"]
    assert "loyalty_tier" not in body1
    assert body1["total_yen"] == 39600  # 44000 - 10%

    st2, hdrs2, body2 = ac.call_wsgi(app, "POST", "/v2/bookings", payload)
    assert st2 == "201 Created"
    assert "Deprecation" not in hdrs2
    assert body2["currency"] == "JPY"
    assert body2["loyalty_tier"] == "gold"
    assert body2["discount_yen"] == 4400


def test_examples_and_milestones() -> None:
    assert ex_strict.parse_strict_int(5, min_value=1, max_value=10) == 5
    with pytest.raises(ValueError):
        ex_strict.parse_strict_int(False, min_value=0, max_value=10)

    prob = ex_prob.ProblemDetail(
        type_uri="https://example/p",
        title="Bad",
        status=422,
        detail="Invalid",
        instance="/x",
    )
    assert prob.to_dict()["status"] == 422

    b_v2 = ex_evol.BookingV2("bk-1", "rm-1", "Aoi", 14000, "gold")
    assert "loyalty_tier" not in b_v2.to_v1_dict()
    assert b_v2.to_v2_dict()["loyalty_tier"] == "gold"

    cmd = m1.validate_create_booking(
        {
            "room_id": "rm-301",
            "guest_name": "Yuki",
            "guests": 2,
            "check_in": "2026-05-10",
            "check_out": "2026-05-12",
        }
    )
    assert cmd.loyalty_tier == "standard"

    p500 = m2.map_exception_to_problem(
        RuntimeError("secret"), "/v2/bookings", correlation_id="err-1"
    )
    assert p500.status == 500 and "secret" not in p500.body["detail"]

    hdrs = m3.V1_LIFECYCLE.response_headers("/bookings")
    assert ("Deprecation", "true") in hdrs


def test_debugging_lab_bool_bypass_and_traceback_leak() -> None:
    with pytest.raises(AssertionError, match="Boundary breach"):
        ex_bug.trigger_bug()
