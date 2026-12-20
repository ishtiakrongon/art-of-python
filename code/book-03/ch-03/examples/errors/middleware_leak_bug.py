"""Intentional Bug: Shared default response headers + swallowed 500 errors."""

from __future__ import annotations

from collections.abc import Callable


class BuggyResponse:
    # BUG 1: Mutable default dict shared across EVERY Response instance!
    def __init__(
        self,
        status: int,
        body: str,
        headers: dict[str, str] = {},  # noqa: B006
    ) -> None:
        self.status = status
        self.body = body
        self.headers = headers


def buggy_error_middleware(
    call_next: Callable[[], BuggyResponse],
) -> BuggyResponse:
    try:
        return call_next()
    except Exception:
        # BUG 2: Swallowing crashes as 200 OK hides outages from monitoring!
        return BuggyResponse(200, "Everything is fine")


def trigger_bug() -> None:
    """Request 1 leaks X-User-Token into Request 2 via shared default dict."""
    resp_alice = BuggyResponse(200, "alice")
    resp_alice.headers["X-User-Token"] = "secret-alice-token"

    resp_bob = BuggyResponse(200, "bob")
    assert "X-User-Token" not in resp_bob.headers, (
        f"Header leak bug! Bob received Alice's header: {resp_bob.headers!r}"
    )


def trigger_swallowed_error_bug() -> None:
    """Crash inside handler silently turns into 200 OK."""

    def crashing_handler() -> BuggyResponse:
        raise RuntimeError("Database connection lost!")

    resp = buggy_error_middleware(crashing_handler)
    assert resp.status == 500, (
        f"Swallowed exception bug! Expected 500, got {resp.status}"
    )


if __name__ == "__main__":
    trigger_bug()
