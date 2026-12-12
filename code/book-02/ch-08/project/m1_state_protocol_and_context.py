"""Milestone 1: RentalState Protocol, default-deny base, initial states."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol


class StateName(StrEnum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    CHECKED_OUT = "CHECKED_OUT"
    INSPECTING = "INSPECTING"
    MAINTENANCE = "MAINTENANCE"


class InvalidStateTransitionError(Exception):
    """Raised when an action is forbidden in the equipment's current state."""


class RentalState(Protocol):
    """Contract shared by every concrete state of an EquipmentRental."""

    @property
    def name(self) -> StateName: ...

    def reserve(self, rental: EquipmentRental, member_id: str) -> None: ...

    def cancel_reservation(
        self, rental: EquipmentRental, member_id: str
    ) -> None: ...


class _BaseRentalState:
    """Default-deny helper: subclasses override only legal transitions."""

    name: StateName

    def _reject(self, action: str) -> None:
        raise InvalidStateTransitionError(
            f"Action {action!r} is not allowed in state {self.name}."
        )

    def reserve(self, rental: EquipmentRental, member_id: str) -> None:
        self._reject("reserve")

    def cancel_reservation(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        self._reject("cancel_reservation")


class AvailableState(_BaseRentalState):
    name = StateName.AVAILABLE

    def reserve(self, rental: EquipmentRental, member_id: str) -> None:
        cleaned = member_id.strip()
        if not cleaned:
            raise ValueError("member_id must not be blank.")
        rental._set_borrower(cleaned)
        rental._transition_to(ReservedState())


class ReservedState(_BaseRentalState):
    name = StateName.RESERVED

    def cancel_reservation(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        if member_id.strip() != rental.borrower_id:
            raise PermissionError(
                "Only the reserving member may cancel this reservation."
            )
        rental._set_borrower(None)
        rental._transition_to(AvailableState())


class EquipmentRental:
    """Context delegating lifecycle actions to its current RentalState."""

    def __init__(self, asset_id: str, title: str) -> None:
        if not asset_id.strip() or not title.strip():
            raise ValueError("asset_id and title must not be blank.")
        self.asset_id = asset_id.strip()
        self.title = title.strip()
        self._borrower_id: str | None = None
        self._state: RentalState = AvailableState()

    @property
    def state_name(self) -> StateName:
        return self._state.name

    @property
    def borrower_id(self) -> str | None:
        return self._borrower_id

    def _set_borrower(self, member_id: str | None) -> None:
        self._borrower_id = member_id

    def _transition_to(self, next_state: RentalState) -> None:
        self._state = next_state

    def reserve(self, member_id: str) -> None:
        self._state.reserve(self, member_id)

    def cancel_reservation(self, member_id: str) -> None:
        self._state.cancel_reservation(self, member_id)


if __name__ == "__main__":
    gear = EquipmentRental("CAM-04", "Cinema Camera 4K")
    print("Initial:", gear.state_name)
    gear.reserve("M-201")
    print("Reserved:", gear.state_name, "by", gear.borrower_id)
    gear.cancel_reservation("M-201")
    print("Cancelled:", gear.state_name, "borrower=", gear.borrower_id)
