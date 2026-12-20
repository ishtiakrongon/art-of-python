"""Compare verb-heavy RPC endpoints against resource-oriented REST routes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteSpec:
    method: str
    path: str
    purpose: str
    success_status: int


RPC_STYLE_ROUTES: tuple[RouteSpec, ...] = (
    RouteSpec("POST", "/createRoom", "Create a room", 200),
    RouteSpec("POST", "/getRoomById", "Fetch one room", 200),
    RouteSpec("POST", "/updateRoomRate", "Change nightly rate", 200),
    RouteSpec("POST", "/deleteRoomByNumber", "Remove a room", 200),
    RouteSpec("POST", "/bookRoomForGuest", "Create a booking", 200),
)

REST_RESOURCE_ROUTES: tuple[RouteSpec, ...] = (
    RouteSpec("POST", "/rooms", "Create a room resource", 201),
    RouteSpec("GET", "/rooms/{room_id}", "Fetch one room", 200),
    RouteSpec("PATCH", "/rooms/{room_id}", "Partially update a room", 200),
    RouteSpec("DELETE", "/rooms/{room_id}", "Delete a room", 204),
    RouteSpec(
        "POST",
        "/rooms/{room_id}/bookings",
        "Create a booking under a room",
        201,
    ),
)


def summarize_contract(routes: tuple[RouteSpec, ...]) -> list[str]:
    """Format route table entries as concise HTTP contract lines."""
    return [
        f"{r.method:<6} {r.path:<26} -> {r.success_status} ({r.purpose})"
        for r in routes
    ]


if __name__ == "__main__":
    print("=== REST Resource Contract ===")
    for line in summarize_contract(REST_RESOURCE_ROUTES):
        print(line)
