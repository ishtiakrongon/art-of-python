"""Pytest verification suite for Book 3, Chapter 2."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH02_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH02_DIR / "project"
EXAMPLES_DIR = CH02_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


he = load_module(PROJECT_DIR / "http_engine.py", "b03_c02_http_engine")
m1 = load_module(PROJECT_DIR / "m1_request_parser.py", "b03_c02_m1")
m2 = load_module(PROJECT_DIR / "m2_response_serializer.py", "b03_c02_m2")
m3 = load_module(PROJECT_DIR / "m3_etag_cache.py", "b03_c02_m3")
ex_parse = load_module(EXAMPLES_DIR / "raw_http_parse.py", "b03_c02_ex_parse")
ex_meth = load_module(EXAMPLES_DIR / "method_semantics.py", "b03_c02_ex_meth")
ex_etag = load_module(EXAMPLES_DIR / "etag_conditional.py", "b03_c02_ex_etag")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "header_case_and_get_bug.py", "b03_c02_ex_bug"
)


def test_request_parser_framing_and_host_guards() -> None:
    with pytest.raises(he.HttpParseError, match="CRLF-CRLF"):
        he.parse_http_request(b"GET / HTTP/1.1\r\nHost: a")
    with pytest.raises(he.HttpParseError, match="Host"):
        he.parse_http_request(b"GET / HTTP/1.1\r\n\r\n")
    with pytest.raises(he.HttpParseError, match="Truncated"):
        he.parse_http_request(
            b"POST /x HTTP/1.1\r\nHost: a\r\nContent-Length: 10\r\n\r\nhi"
        )


def test_response_serializer_blocks_crlf_injection() -> None:
    with pytest.raises(ValueError, match="CRLF"):
        he.HttpResponse(200, {"X-Test": "ok\r\nSet-Cookie: evil=1"}, b"hi")


def test_etag_conditional_get_head_and_content_negotiation() -> None:
    engine = he.HttpEngine({"/rooms/402": {"room": "402", "rate_yen": 18500}})
    resp1 = engine.handle_raw(
        b"GET /rooms/402 HTTP/1.1\r\nHost: api.example\r\n\r\n"
    )
    assert resp1.startswith(b"HTTP/1.1 200 OK\r\n")
    head1, _, body1 = resp1.partition(b"\r\n\r\n")
    assert b'"rate_yen":18500' in body1

    etag = [
        line.split(": ", 1)[1]
        for line in head1.decode("ascii").split("\r\n")
        if line.startswith("ETag:")
    ][0]

    # Case-insensitive header name must still trigger 304 Not Modified!
    resp2 = engine.handle_raw(
        b"GET /rooms/402 HTTP/1.1\r\n"
        b"host: api.example\r\n"
        b"if-none-match: " + etag.encode("ascii") + b"\r\n\r\n"
    )
    assert resp2.startswith(b"HTTP/1.1 304 Not Modified\r\n")
    assert resp2.endswith(b"\r\n\r\n")

    # HEAD returns Content-Length metadata with zero body bytes
    resp_head = engine.handle_raw(
        b"HEAD /rooms/402 HTTP/1.1\r\nHost: api.example\r\n\r\n"
    )
    assert resp_head.startswith(b"HTTP/1.1 200 OK\r\n")
    assert f"Content-Length: {len(body1)}".encode() in resp_head
    assert resp_head.endswith(b"\r\n\r\n")

    # Content negotiation: text/plain works; application/xml -> 406
    resp_txt = engine.handle_raw(
        b"GET /rooms/402 HTTP/1.1\r\n"
        b"Host: api.example\r\n"
        b"Accept: text/plain\r\n\r\n"
    )
    assert b"Content-Type: text/plain" in resp_txt
    assert b"rate_yen=18500" in resp_txt

    resp_406 = engine.handle_raw(
        b"GET /rooms/402 HTTP/1.1\r\n"
        b"Host: api.example\r\n"
        b"Accept: application/xml\r\n\r\n"
    )
    assert resp_406.startswith(b"HTTP/1.1 406 Not Acceptable\r\n")


def test_idempotent_put_and_delete_change_etag() -> None:
    engine = he.HttpEngine()
    put_body = b'{"room":"501","rate_yen":22000}'
    put_req = (
        b"PUT /rooms/501 HTTP/1.1\r\n"
        b"Host: api.example\r\n"
        + f"Content-Length: {len(put_body)}\r\n\r\n".encode()
        + put_body
    )
    first = engine.handle_raw(put_req)
    second = engine.handle_raw(put_req)
    assert first.startswith(b"HTTP/1.1 201 Created\r\n")
    assert second.startswith(b"HTTP/1.1 200 OK\r\n")

    del_req = b"DELETE /rooms/501 HTTP/1.1\r\nHost: api.example\r\n\r\n"
    assert engine.handle_raw(del_req).startswith(b"HTTP/1.1 204 No Content")
    assert engine.handle_raw(del_req).startswith(b"HTTP/1.1 204 No Content")


def test_examples_and_milestones() -> None:
    method, target, headers, body = ex_parse.parse_raw_http_request(
        b"GET /ping HTTP/1.1\r\nHost: localhost\r\n\r\n"
    )
    assert (method, target, headers["host"], body) == (
        "GET",
        "/ping",
        "localhost",
        b"",
    )
    assert ex_meth.can_proxy_auto_retry("PUT") is True
    assert ex_meth.can_proxy_auto_retry("POST") is False

    s1, h1, _ = ex_etag.conditional_get(b"hello")
    s2, _, b2 = ex_etag.conditional_get(b"hello", if_none_match=h1["ETag"])
    assert (s1, s2, b2) == (200, 304, b"")

    parsed = m1.parse_http_request(
        b"GET /a HTTP/1.1\r\nHost: example.com\r\n\r\n"
    )
    assert parsed.header("HOST") == "example.com"
    wire = m2.serialize_http_response(m2.HttpResponse(200, {}, b"ok"))
    assert b"Content-Length: 2\r\n" in wire
    assert m3.etag_matches("*", '"any"')


def test_debugging_lab_header_case_and_unsafe_get_bugs() -> None:
    with pytest.raises(AssertionError, match="Case-sensitive header bug"):
        ex_bug.trigger_bug()
    with pytest.raises(AssertionError, match="Unsafe GET bug"):
        ex_bug.trigger_unsafe_get_bug()
