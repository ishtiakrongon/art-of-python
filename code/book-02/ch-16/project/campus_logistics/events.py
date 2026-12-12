"""Typed domain events and Observer EventBus for Campus Logistics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CopyReserved:
    copy_id: str
    borrower: str
    branch_code: str


@dataclass(frozen=True, slots=True)
class CopyLoaned:
    copy_id: str
    borrower: str
    branch_code: str


@dataclass(frozen=True, slots=True)
class TransferDispatched:
    request_id: str
    copy_id: str
    origin_branch: str
    destination_branch: str
    route: tuple[str, ...]
    total_minutes: int


@dataclass(frozen=True, slots=True)
class TransferArrived:
    copy_id: str
    branch_code: str


@dataclass(frozen=True, slots=True)
class CopyReturned:
    copy_id: str
    branch_code: str


type LogisticsEvent = (
    CopyReserved
    | CopyLoaned
    | TransferDispatched
    | TransferArrived
    | CopyReturned
)


class EventObserver(Protocol):
    """Subscriber contract notified synchronously after UoW commits."""

    def on_event(self, event: LogisticsEvent) -> None: ...


class EventBus:
    """In-process publish/subscribe dispatcher with zero global state."""

    def __init__(self) -> None:
        self._observers: list[EventObserver] = []

    def subscribe(self, observer: EventObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: EventObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event: LogisticsEvent) -> None:
        for observer in list(self._observers):
            observer.on_event(event)


class AuditLogObserver:
    """Observer recording human-readable lifecycle audit lines."""

    def __init__(self) -> None:
        self.entries: list[str] = []

    def on_event(self, event: LogisticsEvent) -> None:
        match event:
            case CopyReserved(copy_id=cid, borrower=who, branch_code=br):
                self.entries.append(f"RESERVED {cid} for {who} at {br}")
            case CopyLoaned(copy_id=cid, borrower=who, branch_code=br):
                self.entries.append(f"LOANED {cid} to {who} at {br}")
            case TransferDispatched(
                request_id=req,
                copy_id=cid,
                route=route,
                total_minutes=mins,
            ):
                joined = " -> ".join(route)
                self.entries.append(
                    f"TRANSFER {req} ({cid}): {joined} ({mins}m)"
                )
            case TransferArrived(copy_id=cid, branch_code=br):
                self.entries.append(f"ARRIVED {cid} at {br}")
            case CopyReturned(copy_id=cid, branch_code=br):
                self.entries.append(f"RETURNED {cid} at {br}")


class TransferMetricsObserver:
    """Observer aggregating operational loan and transfer metrics."""

    def __init__(self) -> None:
        self.loans_issued = 0
        self.transfers_dispatched = 0
        self.transfers_arrived = 0
        self.total_route_minutes = 0

    def on_event(self, event: LogisticsEvent) -> None:
        match event:
            case CopyLoaned():
                self.loans_issued += 1
            case TransferDispatched(total_minutes=mins):
                self.transfers_dispatched += 1
                self.total_route_minutes += mins
            case TransferArrived():
                self.transfers_arrived += 1
            case _:
                pass
