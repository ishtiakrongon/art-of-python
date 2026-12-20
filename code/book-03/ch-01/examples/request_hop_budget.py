"""Model an end-to-end backend request hop budget."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Hop:
    name: str
    latency_ms: float
    is_cold_setup: bool = False


def total_latency_ms(hops: list[Hop], *, warm_connection: bool) -> float:
    """Sum request hops, skipping TCP/TLS/DNS setup on keep-alive reuse."""
    active = [
        hop for hop in hops if not (warm_connection and hop.is_cold_setup)
    ]
    return round(sum(hop.latency_ms for hop in active), 2)


REQUEST_HOPS: list[Hop] = [
    Hop("DNS lookup", 18.0, is_cold_setup=True),
    Hop("TCP 3-way handshake", 12.0, is_cold_setup=True),
    Hop("TLS 1.3 handshake", 14.0, is_cold_setup=True),
    Hop("Reverse proxy (LB)", 1.5),
    Hop("Stateless API worker", 4.2),
    Hop("Primary DB query (indexed)", 2.8),
    Hop("JSON serialize & return", 0.5),
]


if __name__ == "__main__":
    cold = total_latency_ms(REQUEST_HOPS, warm_connection=False)
    warm = total_latency_ms(REQUEST_HOPS, warm_connection=True)
    print(f"Cold request total: {cold:.2f} ms")
    print(f"Warm keep-alive total: {warm:.2f} ms")
    print(f"Saved by connection pooling: {cold - warm:.2f} ms")
