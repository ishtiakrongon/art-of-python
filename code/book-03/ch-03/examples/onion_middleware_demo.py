"""Demonstrate onion middleware execution order and structured JSON logs."""

from __future__ import annotations

import json
from collections.abc import Callable

Handler = Callable[[dict[str, str]], dict[str, str]]
Middleware = Callable[[dict[str, str], Handler], dict[str, str]]


def compose_onion(handler: Handler, middlewares: list[Middleware]) -> Handler:
    """Wrap handler so middlewares[0] runs outermost (first in, last out)."""
    wrapped = handler
    for mw in reversed(middlewares):
        next_fn = wrapped

        def layer(
            req: dict[str, str],
            _mw: Middleware = mw,
            _next: Handler = next_fn,
        ) -> dict[str, str]:
            return _mw(req, _next)

        wrapped = layer
    return wrapped


def trace_middleware(name: str, events: list[str]) -> Middleware:
    def middleware(req: dict[str, str], call_next: Handler) -> dict[str, str]:
        events.append(f"enter:{name}")
        resp = call_next(req)
        events.append(f"exit:{name}")
        return resp

    return middleware


if __name__ == "__main__":
    trace: list[str] = []
    pipeline = compose_onion(
        lambda req: {"status": "200", "path": req["path"]},
        [
            trace_middleware("request_id", trace),
            trace_middleware("timing", trace),
            trace_middleware("error_boundary", trace),
        ],
    )
    result = pipeline({"path": "/rooms/402"})
    print(json.dumps({"trace": trace, "result": result}))
