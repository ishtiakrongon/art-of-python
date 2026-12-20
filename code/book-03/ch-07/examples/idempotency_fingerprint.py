"""Canonical SHA-256 request fingerprinting for Idempotency-Key safety."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def request_fingerprint(
    method: str, path: str, payload: dict[str, Any]
) -> str:
    """Hash method, path, and canonical sorted JSON payload with SHA-256."""
    canonical_body = json.dumps(
        payload, sort_keys=True, separators=(",", ":")
    )
    material = f"{method.upper()}:{path}:{canonical_body}".encode()
    return hashlib.sha256(material).hexdigest()


if __name__ == "__main__":
    p1 = {"room_id": "rm-301", "nights": 2, "guest": "Aoi"}
    p2 = {"guest": "Aoi", "nights": 2, "room_id": "rm-301"}
    p3 = {"room_id": "rm-301", "nights": 5, "guest": "Aoi"}
    h1 = request_fingerprint("POST", "/bookings", p1)
    h2 = request_fingerprint("POST", "/bookings", p2)
    h3 = request_fingerprint("POST", "/bookings", p3)
    print("Same body, reordered keys equal?", h1 == h2)
    print("Modified nights equal?", h1 == h3)
