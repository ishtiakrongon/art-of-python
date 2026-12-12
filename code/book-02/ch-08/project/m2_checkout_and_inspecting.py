"""Milestone 2: Add CheckedOutState and InspectingState with strict guards."""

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
    pass


class RentalState(Protocol):
    @property
    def name(self) -> StateName: ...

    def reserve(self, rental: EquipmentRental, member_id: str) -> None: ...

    def cancel_reservation(
        self, rental: EquipmentRental, member_id: str
    ) -> None: ...

    def checkout(self, rental: EquipmentRental, member_id: str) -> None: ...

    def return_equipment(
        self, rental: EquipmentRental, member_id: str
    ) -> None: ...

    def pass_inspection(
        self, rental: EquipmentRental, inspector_id: str
    ) -> None: ...


class _BaseRentalState:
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

    def checkout(self, rental: EquipmentRental, member_id: str) -> None:
        self._reject("checkout")

    def return_equipment(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        self._reject("return_equipment")

    def pass_inspection(
        self, rental: EquipmentRental, inspector_id: str
    ) -> None:
        self._reject("pass_inspection")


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
            raise PermissionError("Only the reserving member may cancel.")
        rental._set_borrower(None)
        rental._transition_to(AvailableState())

    def checkout(self, rental: EquipmentRental, member_id: str) -> None:
        # Guard BEFORE transition: failed pickup never mutates state!
        if member_id.strip() != rental.borrower_id:
            raise PermissionError(
                f"{member_id!r} cannot pick up reservation for "
                f"{rental.borrower_id!r}."
            )
        rental._transition_to(CheckedOutState())


class CheckedOutState(_BaseRentalState):
    name = StateName.CHECKED_OUT

    def return_equipment(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        if member_id.strip() != rental.borrower_id:
            raise PermissionError("Only the active borrower may return gear.")
        rental._set_borrower(None)
        rental._transition_to(InspectingState())


class InspectingState(_BaseRentalState):
    name = StateName.INSPECTING

    def pass_inspection(
        self, rental: EquipmentRental, inspector_id: str
    ) -> None:
        if not inspector_id.strip():
            raise ValueError("inspector_id must not be blank.")
        rental._transition_to(AvailableState())


class EquipmentRental:
    def __init__(self, asset_id: str, title: str) -> None:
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

    def checkout(self, member_id: str) -> None:
        self._state.checkout(self, member_id)

    def return_equipment(self, member_id: str) -> None:
        self._state.return_equipment(self, member_id)

    def pass_inspection(self, inspector_id: str) -> None:
        self._state.pass_inspection(self, inspector_id)


if __name__ == "__main__":
    gear = EquipmentRental("MIC-09", "Shotgun Microphone")
    gear.reserve("M-305")
    gear.checkout("M-305")
    print("Out:", gear.state_name)
    gear.return_equipment("M-305")
    print("Returned:", gear.state_name)
    gear.pass_inspection("STAFF-02")
    print("Ready again:", gear.state_name)
