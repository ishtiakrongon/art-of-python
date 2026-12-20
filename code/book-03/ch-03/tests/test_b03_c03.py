"""Pytest verification suite for Book 3, Chapter 3."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

CH03_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH03_DIR / "project"
EXAMPLES_DIR = CH03_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


mw = load_module(PROJECT_DIR / "miniweb.py", "b03_c03_miniweb")
m1 = load_module(PROJECT_DIR / "m1_request_response.py", "b03_c03_m1")
m2 = load_module(PROJECT_DIR / "m2_path_router.py", "b03_c03_m2")
m3 = load_module(PROJECT_DIR / "m3_middleware_onion.py", "b03_c03_m3")
ex_wsgi = load_module(EXAMPLES_DIR / "raw_wsgi_app.py", "b03_c03_ex_wsgi")
ex_path = load_module(
    EXAMPLES_DIR / "path_template_matcher.py", "b03_c03_ex_path"
)
ex_onion = load_module(
    EXAMPLES_DIR / "onion_middleware_demo.py", "b03_c03_ex_onion"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "middleware_leak_bug.py", "b03_c03_ex_bug"
)


def test_miniweb_routing_404_405_and_json_body() -> None:
    logs: list[str] = []
    client = mw.TestClient(mw.build_demo_app(logs))

    res_get = client.request(
        "GET", "/rooms/402", headers={"X-Request-Id": "req-100"}
    )
    assert res_get.status_code == 200
    assert res_get.json()["rate_yen"] == 18500
    assert res_get.headers["x-request-id"] == "req-100"
    assert (
        res_get.headers["access-control-allow-origin"]
        == "https://staygrid.example"
    )
    assert "x-process-time-ms" in res_get.headers

    res_post = client.request(
        "POST", "/rooms/402/notes", json_body={"note": "extra pillow"}
    )
    assert res_post.status_code == 201
    assert res_post.json() == {"room_id": "402", "note": "extra pillow"}

    res_405 = client.request("DELETE", "/rooms/402")
    assert res_405.status_code == 405
    assert res_405.headers["allow"] == "GET"

    res_404 = client.request("GET", "/does-not-exist")
    assert res_404.status_code == 404


def test_error_boundary_masks_internal_exceptions_and_logs_json() -> None:
    logs: list[str] = []
    client = mw.TestClient(mw.build_demo_app(logs))

    res = client.request(
        "GET", "/boom", headers={"X-Request-Id": "req-crash"}
    )
    assert res.status_code == 500
    assert res.json() == {
        "error": "Internal Server Error",
        "request_id": "req-crash",
    }
    assert b"sensitive" not in res.body

    assert len(logs) == 1
    parsed_log = json.loads(logs[0])
    assert parsed_log["status"] == 500
    assert parsed_log["path"] == "/boom"
    assert parsed_log["request_id"] == "req-crash"


def test_onion_order_and_response_header_isolation() -> None:
    events: list[str] = []
    app = mw.MiniWebApp()

    def make_tracer(name: str):
        def layer(req, call_next):
            events.append(f"in:{name}")
            resp = call_next(req)
            events.append(f"out:{name}")
            return resp

        return layer

    app.use(make_tracer("outer"))
    app.use(make_tracer("inner"))

    @app.route("GET", "/ping")
    def ping(_req):
        events.append("handler")
        return mw.Response.text("pong")

    client = mw.TestClient(app)
    r1 = client.request("GET", "/ping")
    assert r1.status_code == 200
    assert events == [
        "in:outer",
        "in:inner",
        "handler",
        "out:inner",
        "out:outer",
    ]

    # Ensure independent Response instances never share headers dict
    resp_a = mw.Response.text("a")
    resp_a.headers["X-Only-A"] = "1"
    resp_b = mw.Response.text("b")
    assert "X-Only-A" not in resp_b.headers


def test_examples_and_milestones() -> None:
    status, _, body = ex_wsgi.invoke_wsgi_in_process(
        ex_wsgi.hello_wsgi_app, "GET", "/status"
    )
    assert status == "200 OK"
    assert b"GET /status" in body

    assert ex_path.match_template("/rooms/{id}", "/rooms/7") == {"id": "7"}
    assert ex_path.match_template("/rooms/{id}", "/rooms/7/extra") is None

    trace: list[str] = []
    pipe = ex_onion.compose_onion(
        lambda req: {"ok": req["path"]},
        [
            ex_onion.trace_middleware("a", trace),
            ex_onion.trace_middleware("b", trace),
        ],
    )
    assert pipe({"path": "/x"}) == {"ok": "/x"}
    assert trace == ["enter:a", "enter:b", "exit:b", "exit:a"]

    assert m1.Response.text("hi").wsgi_status_line() == "200 OK"
    r = m2.Router()
    r.add_route("GET", "/u/{id}", lambda req: m2.Response(200, b"ok"))
    assert r.dispatch(m2.Request("GET", "/u/42")).status_code == 200
    assert r.dispatch(m2.Request("POST", "/u/42")).status_code == 405

    logs_m3: list[str] = []
    p3 = m3.build_onion(
        lambda _r: m3.Response.json({"ok": True}),
        [
            m3.request_id_middleware,
            m3.make_timing_logger_middleware(logs_m3),
        ],
    )
    res_m3 = p3(m3.Request("GET", "/ok"))
    assert res_m3.status_code == 200
    assert len(logs_m3) == 1


def test_debugging_lab_header_leak_and_swallowed_exception() -> None:
    with pytest.raises(AssertionError, match="Header leak bug"):
        ex_bug.trigger_bug()
    with pytest.raises(AssertionError, match="Swallowed exception bug"):
        ex_bug.trigger_swallowed_error_bug()
