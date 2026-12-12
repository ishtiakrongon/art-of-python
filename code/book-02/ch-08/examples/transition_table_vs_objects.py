"""Pythonic trade-off: data-driven transition table for simple workflows."""

from __future__ import annotations

from enum import StrEnum


class TicketStatus(StrEnum):
    DRAFT = "DRAFT"
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"
    ARCHIVED = "ARCHIVED"


# With zero per-state behavior, a transition table beats 4 classes!
TRANSITIONS: dict[tuple[TicketStatus, str], TicketStatus] = {
    (TicketStatus.DRAFT, "publish"): TicketStatus.OPEN,
    (TicketStatus.OPEN, "resolve"): TicketStatus.RESOLVED,
    (TicketStatus.RESOLVED, "reopen"): TicketStatus.OPEN,
    (TicketStatus.RESOLVED, "archive"): TicketStatus.ARCHIVED,
}


class SupportTicket:
    def __init__(self, ticket_id: str) -> None:
        self.ticket_id = ticket_id
        self.status = TicketStatus.DRAFT

    def apply(self, action: str) -> TicketStatus:
        nxt = TRANSITIONS.get((self.status, action))
        if nxt is None:
            raise ValueError(
                f"Illegal action {action!r} from state {self.status}."
            )
        self.status = nxt
        return self.status


if __name__ == "__main__":
    ticket = SupportTicket("TK-42")
    for act in ("publish", "resolve", "archive"):
        print(f"{act:<8} -> {ticket.apply(act)}")
