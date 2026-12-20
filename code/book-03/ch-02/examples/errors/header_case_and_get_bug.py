"""Intentional Bug: Case-sensitive headers + state-mutating GET endpoint."""

from __future__ import annotations


class BuggyHttpRouter:
    def __init__(self) -> None:
        self.bookings: dict[str, str] = {"res-101": "confirmed"}

    def handle(
        self,
        method: str,
        path: str,
        raw_headers: dict[str, str],
        current_etag: str,
    ) -> tuple[int, str]:
        # BUG 1: Case-sensitive lookup ignores lowercase 'if-none-match'!
        if raw_headers.get("If-None-Match") == current_etag:
            return 304, "Not Modified"

        # BUG 2: Mutating state on a SAFE method (GET) lets crawlers cancel!
        if method == "GET" and path == "/bookings/res-101/cancel":
            self.bookings["res-101"] = "cancelled"
            return 200, "Booking cancelled via GET!"

        return 200, "OK"


def trigger_bug() -> None:
    router = BuggyHttpRouter()
    # Proxy normalized headers to lowercase (valid per RFC 9110 / HTTP/2)
    status, _ = router.handle(
        "GET",
        "/bookings/res-101",
        {"if-none-match": '"abc123"'},
        current_etag='"abc123"',
    )
    assert status == 304, (
        f"Case-sensitive header bug! Expected 304, got {status}"
    )


def trigger_unsafe_get_bug() -> None:
    router = BuggyHttpRouter()
    # A browser link prefetcher safely fetches GET URLs in the background!
    router.handle("GET", "/bookings/res-101/cancel", {}, '"abc123"')
    assert router.bookings["res-101"] == "confirmed", (
        "Unsafe GET bug! Background GET prefetcher cancelled booking res-101!"
    )


if __name__ == "__main__":
    trigger_bug()
