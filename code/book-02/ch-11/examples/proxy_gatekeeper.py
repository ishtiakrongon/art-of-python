"""Caching Proxy and Protection Proxy sharing the same Protocol."""

from __future__ import annotations

from typing import Protocol


class RateLookup(Protocol):
    def get_rate(self, room_type: str) -> int: ...


class RemoteRateService:
    def __init__(self, table: dict[str, int]) -> None:
        self._table = table
        self.remote_calls = 0

    def get_rate(self, room_type: str) -> int:
        self.remote_calls += 1
        return self._table[room_type]


class CachingRateProxy:
    def __init__(self, target: RateLookup) -> None:
        self._target = target
        self._cache: dict[str, int] = {}

    def get_rate(self, room_type: str) -> int:
        if room_type not in self._cache:
            self._cache[room_type] = self._target.get_rate(room_type)
        return self._cache[room_type]


class StaffOnlyRateProxy:
    def __init__(self, target: RateLookup, role: str) -> None:
        self._target = target
        self._role = role

    def get_rate(self, room_type: str) -> int:
        if self._role not in {"staff", "admin"}:
            raise PermissionError(f"Role '{self._role}' cannot view rates.")
        return self._target.get_rate(room_type)


def main() -> None:
    remote = RemoteRateService({"SUITE": 35_000})
    cached = CachingRateProxy(remote)
    staff_view = StaffOnlyRateProxy(cached, role="staff")

    print(staff_view.get_rate("SUITE"))
    print(staff_view.get_rate("SUITE"))
    print(f"Remote backend calls: {remote.remote_calls}")


if __name__ == "__main__":
    main()
