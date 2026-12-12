"""Complete Reference: Equipment Rental Lifecycle Machine (Chapter 8)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class StateName(StrEnum):
    """Explicit finite states of a rentable media-lab asset."""

    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    CHECKED_OUT = "CHECKED_OUT"
    INSPECTING = "INSPECTING"
    MAINTENANCE = "MAINTENANCE"


class InvalidStateTransitionError(Exception):
    """Raised when an operation is illegal in the asset's current state."""


@dataclass(frozen=True, slots=True)
class AuditEntry:
    """Immutable record of one validated state transition."""

    from_state: StateName
    action: str
    to_state: StateName
    actor: str
    note: str = ""


class RentalState(Protocol):
    """Behavioral contract implemented by all five lifecycle state objects."""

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
    """Default-deny base so each concrete state defines only legal moves."""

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
    """Asset sits on shelf; may be reserved or sent to direct maintenance."""

    name = StateName.AVAILABLE

    def reserve(self, rental: EquipmentRental, member_id: str) -> None:
        actor = member_id.strip()
        if not actor:
            raise ValueError("member_id must not be blank.")
        rental._set_borrower(actor)
        rental._transition_to(ReservedState(), "reserve", actor)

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


class ReservedState(_BaseRentalState):
    """Asset is held for one specific borrower until pickup or cancel."""

    name = StateName.RESERVED

    def cancel_reservation(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        actor = member_id.strip()
        if actor != rental.borrower_id:
            raise PermissionError(
                f"{actor!r} cannot cancel reservation held by "
                f"{rental.borrower_id!r}."
            )
        rental._set_borrower(None)
        rental._transition_to(AvailableState(), "cancel_reservation", actor)

    def checkout(self, rental: EquipmentRental, member_id: str) -> None:
        actor = member_id.strip()
        if actor != rental.borrower_id:
            raise PermissionError(
                f"{actor!r} cannot check out asset reserved by "
                f"{rental.borrower_id!r}."
            )
        rental._transition_to(CheckedOutState(), "checkout", actor)


class CheckedOutState(_BaseRentalState):
    """Asset is in the field with the active borrower."""

    name = StateName.CHECKED_OUT

    def return_equipment(
        self, rental: EquipmentRental, member_id: str
    ) -> None:
        actor = member_id.strip()
        if actor != rental.borrower_id:
            raise PermissionError(
                f"{actor!r} cannot return asset checked out by "
                f"{rental.borrower_id!r}."
            )
        rental._set_borrower(None)
        rental._transition_to(InspectingState(), "return_equipment", actor)


class InspectingState(_BaseRentalState):
    """Returned asset awaiting staff verification before reuse."""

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
    """Asset offline for repair until cleared by a technician."""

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
    """Context object delegating every lifecycle call to its active State."""

    def __init__(self, asset_id: str, title: str) -> None:
        if not asset_id.strip() or not title.strip():
            raise ValueError("asset_id and title must not be blank.")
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

    def render_audit_trail(self) -> str:
        header = f"AUDIT TRAIL — {self.asset_id} ({self.title})"
        divider = "-" * 66
        lines = [header, divider]
        for idx, entry in enumerate(self._audit, start=1):
            suffix = f" [{entry.note}]" if entry.note else ""
            lines.append(
                f"{idx:>2}. {entry.from_state:<11} --({entry.action})--> "
                f"{entry.to_state:<11} | by {entry.actor}{suffix}"
            )
        lines.append(divider)
        lines.append(f"Current State: {self.state_name}")
        return "\n".join(lines)


def main() -> None:
    camera = EquipmentRental("CAM-04", "4K Cinema Camera")
    camera.reserve("M-101")
    camera.checkout("M-101")
    camera.return_equipment("M-101")
    camera.flag_damage("STAFF-02", "Scratched ND filter")
    camera.complete_repair("TECH-01", "Replaced ND filter & cleaned sensor")
    camera.reserve("M-205")
    camera.checkout("M-205")
    camera.return_equipment("M-205")
    camera.pass_inspection("STAFF-02")
    print(camera.render_audit_trail())


if __name__ == "__main__":
    main()
