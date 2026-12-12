"""Collection-like Repository Protocol with zero persistence leakage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class GuestProfile:
    """Domain entity representing a registered hotel guest."""

    guest_id: str
    full_name: str
    loyalty_tier: str = "standard"
    active: bool = True


class GuestRepository(Protocol):
    """Domain-facing port that feels like an in-memory collection."""

    def get(self, guest_id: str) -> GuestProfile | None: ...

    def add(self, guest: GuestProfile) -> None: ...

    def list_active(self) -> list[GuestProfile]: ...


class InMemoryGuestRepository:
    """Fast dictionary-backed adapter for tests and local prototypes."""

    def __init__(self) -> None:
        self._guests: dict[str, GuestProfile] = {}

    def get(self, guest_id: str) -> GuestProfile | None:
        return self._guests.get(guest_id)

    def add(self, guest: GuestProfile) -> None:
        if guest.guest_id in self._guests:
            msg = f"Guest {guest.guest_id!r} already exists."
            raise ValueError(msg)
        self._guests[guest.guest_id] = guest

    def list_active(self) -> list[GuestProfile]:
        return sorted(
            (g for g in self._guests.values() if g.active),
            key=lambda g: g.guest_id,
        )


def register_vip_guest(
    repo: GuestRepository, guest_id: str, full_name: str
) -> GuestProfile:
    """Application function depending ONLY on the Repository Protocol."""
    profile = GuestProfile(
        guest_id=guest_id,
        full_name=full_name,
        loyalty_tier="vip",
    )
    repo.add(profile)
    return profile


if __name__ == "__main__":
    guest_repo = InMemoryGuestRepository()
    register_vip_guest(guest_repo, "G-101", "Hana Sato")
    register_vip_guest(guest_repo, "G-102", "Kenji Mori")
    for guest in guest_repo.list_active():
        print(f"{guest.guest_id}: {guest.full_name} ({guest.loyalty_tier})")
