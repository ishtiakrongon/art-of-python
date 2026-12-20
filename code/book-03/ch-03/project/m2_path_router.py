"""Milestone 2: Parameterized URL router with 404 vs 405 handling."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

PARAM_PATTERN = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


@dataclass(slots=True)
class Request:
    method: str
    path: str
    headers: dict[str, str] = field(default_factory=dict)
    path_params: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class Response:
    status_code: int = 200
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)


Handler = Callable[[Request], Response]


@dataclass(frozen=True, slots=True)
class Route:
    method: str
    template: str
    regex: re.Pattern[str]
    handler: Handler


def compile_template(template: str) -> re.Pattern[str]:
    """Compile '/rooms/{room_id}' into an exact anchored regex."""
    if not template.startswith("/"):
        raise ValueError("Route template must start with '/'.")
    pieces: list[str] = []
    cursor = 0
    for match in PARAM_PATTERN.finditer(template):
        pieces.append(re.escape(template[cursor : match.start()]))
        pieces.append(f"(?P<{match.group(1)}>[^/]+)")
        cursor = match.end()
    pieces.append(re.escape(template[cursor:]))
    return re.compile("^" + "".join(pieces) + "$")


class Router:
    """Dispatches requests by path template and HTTP method."""

    def __init__(self) -> None:
        self._routes: list[Route] = []

    def add_route(self, method: str, template: str, handler: Handler) -> None:
        self._routes.append(
            Route(
                method=method.upper(),
                template=template,
                regex=compile_template(template),
                handler=handler,
            )
        )

    def route(
        self, method: str, template: str
    ) -> Callable[[Handler], Handler]:
        def decorator(func: Handler) -> Handler:
            self.add_route(method, template, func)
            return func

        return decorator

    def dispatch(self, req: Request) -> Response:
        allowed_methods: set[str] = set()
        for route in self._routes:
            matched = route.regex.match(req.path)
            if matched is None:
                continue
            if route.method == req.method:
                req.path_params = matched.groupdict()
                return route.handler(req)
            allowed_methods.add(route.method)

        if allowed_methods:
            allow_header = ", ".join(sorted(allowed_methods))
            return Response(
                405,
                b"Method Not Allowed",
                {"Allow": allow_header, "Content-Type": "text/plain"},
            )
        return Response(404, b"Not Found", {"Content-Type": "text/plain"})


if __name__ == "__main__":
    router = Router()

    @router.route("GET", "/rooms/{room_id}")
    def get_room(req: Request) -> Response:
        room = req.path_params["room_id"]
        return Response(200, f"room={room}".encode())

    ok: Any = router.dispatch(Request("GET", "/rooms/402"))
    bad_method: Any = router.dispatch(Request("DELETE", "/rooms/402"))
    missing: Any = router.dispatch(Request("GET", "/unknown"))
    print(f"GET /rooms/402    -> {ok.status_code} {ok.body.decode()}")
    print(
        f"DELETE /rooms/402 -> {bad_method.status_code} "
        f"Allow={bad_method.headers['Allow']}"
    )
    print(f"GET /unknown      -> {missing.status_code}")
