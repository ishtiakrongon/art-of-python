"""Milestone 3: Add MaintenanceState branch and immutable audit trail."""

from __future__ import annotations

from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class AuditEntry:
    from_state: StateName
    action: str
    to_state: StateName
    actor: str
    note: str = ""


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

    def flag_damage(
        self, rental: EquipmentRental, inspector_id: str, issue: str
    ) -> None: ...

    def complete_repair(
        self, rental: EquipmentRental, tech_id: str, summary: str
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

    def flag_damage(
        self, rental: EquipmentRental, inspector_id: str, issue: str
    ) -> None:
        self._reject("flag_damage")

    def complete_repair(
        self, rental: EquipmentRental, tech_id: str, summary: str
    ) -> None:
        self._reject("complete_repair")


class AvailableState(_BaseRentalState):
    name = StateName.AVAILABLE

    def reserve(self, rental: EquipmentRental, member_id: str) -> None:
        actor = member_id.strip()
        if not actor:
            raise ValueError("member_id must not be blank.")
        rental._set_borrower(actor)
        rental._transition_to(ReservedState(), "reserve", actor)


class ReservedState(_BaseRentalState):
    name = StateName.RESERVED

    def cancel_reservation(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        actor = member_id.strip()
        if actor != rental.borrower_id:
            raise PermissionError("Only the reserving member may cancel.")
        rental._set_borrower(None)
        rental._transition_to(AvailableState(), "cancel_reservation", actor)

    def checkout(self, rental: EquipmentRental, member_id: str) -> None:
        actor = member_id.strip()
        if actor != rental.borrower_id:
            raise PermissionError("Borrower does not match reservation.")
        rental._transition_to(CheckedOutState(), "checkout", actor)


class CheckedOutState(_BaseRentalState):
    name = StateName.CHECKED_OUT

    def return_equipment(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        actor = member_id.strip()
        if actor != rental.borrower_id:
            raise PermissionError("Only the active borrower may return gear.")
        rental._set_borrower(None)
        rental._transition_to(InspectingState(), "return_equipment", actor)


class InspectingState(_BaseRentalState):
    name = StateName.INSPECTING

    def pass_inspection(
        self, rental: EquipmentRental, inspector_id: str
    ) -> None:
        actor = inspector_id.strip()
        if not actor:
            raise ValueError("inspector_id must not be blank.")
        rental._transition_to(AvailableState(), "pass_inspection", actor)

    def flag_damage(
        self, rental: EquipmentRental, inspector_id: str, issue: str
    ) -> None:
        actor = inspector_id.strip()
        cleaned_issue = issue.strip()
        if not actor or not cleaned_issue:
            raise ValueError("inspector_id and issue must not be blank.")
        rental._transition_to(
            MaintenanceState(), "flag_damage", actor, cleaned_issue
        )


class MaintenanceState(_BaseRentalState):
    name = StateName.MAINTENANCE

    def complete_repair(
        self, rental: EquipmentRental, tech_id: str, summary: str
    ) -> None:
        actor = tech_id.strip()
        cleaned_summary = summary.strip()
        if not actor or not cleaned_summary:
            raise ValueError("tech_id and summary must not be blank.")
        rental._transition_to(
            AvailableState(), "complete_repair", actor, cleaned_summary
        )


class EquipmentRental:
    def __init__(self, asset_id: str, title: str) -> None:
        self.asset_id = asset_id.strip()
        self.title = title.strip()
        self._borrower_id: str | None = None
        self._state: RentalState = AvailableState()
        self._audit: list[AuditEntry] = []

    @property
    def state_name(self) -> StateName:
        return self._state.name

    @property
    def borrower_id(self) -> str | None:
        return self._borrower_id

    @property
    def audit_trail(self) -> tuple[AuditEntry, ...]:
        return tuple(self._audit)

    def _set_borrower(self, member_id: str | None) -> None:
        self._borrower_id = member_id

    def _transition_to(
        self,
        next_state: RentalState,
        action: str,
        actor: str,
        note: str = "",
    ) -> None:
        prev = self._state.name
        self._state = next_state
        self._audit.append(
            AuditEntry(prev, action, next_state.name, actor, note)
        )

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

    def flag_damage(self, inspector_id: str, issue: str) -> None:
        self._state.flag_damage(self, inspector_id, issue)

    def complete_repair(self, tech_id: str, summary: str) -> None:
        self._state.complete_repair(self, tech_id, summary)


if __name__ == "__main__":
    gear = EquipmentRental("PROJ-07", "Laser Projector")
    gear.reserve("M-101")
    gear.checkout("M-101")
    gear.return_equipment("M-101")
    gear.flag_damage("STAFF-01", "Dim bulb")
    gear.complete_repair("TECH-04", "Replaced laser lamp")
    print(f"Final state: {gear.state_name} ({len(gear.audit_trail)} events)")
