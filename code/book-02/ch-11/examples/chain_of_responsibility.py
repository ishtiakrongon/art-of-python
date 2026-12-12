"""Minimal Chain of Responsibility request filter pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class IncomingRequest:
    token: str
    path: str
    payload_bytes: int


@dataclass(frozen=True, slots=True)
class Response:
    status: int
    body: str


class RequestHandler(Protocol):
    def handle(self, request: IncomingRequest) -> Response: ...


class BaseFilter:
    def __init__(self, next_handler: RequestHandler) -> None:
        self._next = next_handler

    def handle(self, request: IncomingRequest) -> Response:
        return self._next.handle(request)


class TokenAuthFilter(BaseFilter):
    def __init__(
        self, valid_tokens: set[str], next_handler: RequestHandler
    ) -> None:
        super().__init__(next_handler)
        self._valid_tokens = valid_tokens

    def handle(self, request: IncomingRequest) -> Response:
        if request.token not in self._valid_tokens:
            return Response(401, "Unauthorized: invalid token")
        return self._next.handle(request)


class PayloadLimitFilter(BaseFilter):
    def __init__(self, max_bytes: int, next_handler: RequestHandler) -> None:
        super().__init__(next_handler)
        self._max_bytes = max_bytes

    def handle(self, request: IncomingRequest) -> Response:
        if request.payload_bytes > self._max_bytes:
            return Response(413, "Payload too large")
        return self._next.handle(request)


class EchoEndpoint:
    def handle(self, request: IncomingRequest) -> Response:
        return Response(200, f"OK {request.path}")


def main() -> None:
    chain: RequestHandler = TokenAuthFilter(
        {"tok-valid"},
        PayloadLimitFilter(1024, EchoEndpoint()),
    )
    print(chain.handle(IncomingRequest("bad", "/items", 100)))
    print(chain.handle(IncomingRequest("tok-valid", "/items", 4096)))
    print(chain.handle(IncomingRequest("tok-valid", "/items", 120)))


if __name__ == "__main__":
    main()
