"""Milestone 3: Independent observers subscribing to CheckInEvent streams."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class EventKind(StrEnum):
    GUEST_ARRIVED = "GUEST_ARRIVED"
    SERVICE_STARTED = "SERVICE_STARTED"
    SERVICE_COMPLETED = "SERVICE_COMPLETED"
    SLA_BREACHED = "SLA_BREACHED"


@dataclass(frozen=True, slots=True)
class CheckInEvent:
    minute: int
    kind: EventKind
    guest_id: str
    desk_id: int | None = None
    wait_minutes: int = 0
    queue_length: int = 0


class EventObserver(Protocol):
    def on_event(self, event: CheckInEvent) -> None: ...


class EventBus:
    def __init__(self) -> None:
        self._observers: list[EventObserver] = []

    def subscribe(self, observer: EventObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: EventObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event: CheckInEvent) -> None:
        for observer in tuple(self._observers):
            observer.on_event(event)


@dataclass(frozen=True, slots=True)
class GuestArrival:
    guest_id: str
    arrival_minute: int
    service_minutes: int


@dataclass(slots=True)
class ServiceDesk:
    desk_id: int
    current_guest: GuestArrival | None = None
    remaining_minutes: int = 0

    @property
    def is_free(self) -> bool:
        return self.current_guest is None


class WaitTimeMetrics:
    """Observer 1: Aggregates wait times, throughput, and peak queue depth."""

    def __init__(self) -> None:
        self.waits: list[int] = []
        self.completed_count: int = 0
        self.peak_queue_length: int = 0

    @property
    def average_wait(self) -> float:
        if not self.waits:
            return 0.0
        return sum(self.waits) / len(self.waits)

    @property
    def max_wait(self) -> int:
        return max(self.waits, default=0)

    def on_event(self, event: CheckInEvent) -> None:
        if event.queue_length > self.peak_queue_length:
            self.peak_queue_length = event.queue_length
        if event.kind is EventKind.SERVICE_STARTED:
            self.waits.append(event.wait_minutes)
        elif event.kind is EventKind.SERVICE_COMPLETED:
            self.completed_count += 1


class SlaAlertListener:
    """Observer 2: Captures only SLA breach alerts for floor supervisors."""

    def __init__(self) -> None:
        self.alerts: list[str] = []

    def on_event(self, event: CheckInEvent) -> None:
        if event.kind is EventKind.SLA_BREACHED:
            self.alerts.append(
                f"t={event.minute:02d} ALERT: {event.guest_id} waited "
                f"{event.wait_minutes}m (Desk {event.desk_id})"
            )


class AuditLogListener:
    """Observer 3: Records a complete chronological compliance log."""

    def __init__(self) -> None:
        self.entries: list[str] = []

    def on_event(self, event: CheckInEvent) -> None:
        desk = f"D{event.desk_id}" if event.desk_id is not None else "--"
        self.entries.append(
            f"t={event.minute:02d} | {event.kind:<17} "
            f"| {event.guest_id} | {desk} | q={event.queue_length}"
        )


class DeskQueueSimulator:
    def __init__(
        self,
        bus: EventBus,
        desk_count: int,
        sla_wait_limit: int = 4,
    ) -> None:
        self._bus = bus
        self._desks = [ServiceDesk(i + 1) for i in range(desk_count)]
        self._sla_wait_limit = sla_wait_limit
        self._queue: deque[GuestArrival] = deque()

    def run(self, arrivals: Sequence[GuestArrival]) -> int:
        by_minute: dict[int, list[GuestArrival]] = {}
        last_arrival = 0
        for guest in arrivals:
            by_minute.setdefault(guest.arrival_minute, []).append(guest)
            last_arrival = max(last_arrival, guest.arrival_minute)

        minute = 0
        while True:
            for desk in self._desks:
                if desk.current_guest is not None:
                    desk.remaining_minutes -= 1
                    if desk.remaining_minutes == 0:
                        done = desk.current_guest
                        desk.current_guest = None
                        self._bus.publish(
                            CheckInEvent(
                                minute,
                                EventKind.SERVICE_COMPLETED,
                                done.guest_id,
                                desk.desk_id,
                                queue_length=len(self._queue),
                            )
                        )
            for guest in by_minute.get(minute, ()):
                self._queue.append(guest)
                self._bus.publish(
                    CheckInEvent(
                        minute,
                        EventKind.GUEST_ARRIVED,
                        guest.guest_id,
                        queue_length=len(self._queue),
                    )
                )
            for desk in self._desks:
                if desk.is_free and self._queue:
                    nxt = self._queue.popleft()
                    wait = minute - nxt.arrival_minute
                    desk.current_guest = nxt
                    desk.remaining_minutes = nxt.service_minutes
                    self._bus.publish(
                        CheckInEvent(
                            minute,
                            EventKind.SERVICE_STARTED,
                            nxt.guest_id,
                            desk.desk_id,
                            wait_minutes=wait,
                            queue_length=len(self._queue),
                        )
                    )
                    if wait > self._sla_wait_limit:
                        self._bus.publish(
                            CheckInEvent(
                                minute,
                                EventKind.SLA_BREACHED,
                                nxt.guest_id,
                                desk.desk_id,
                                wait_minutes=wait,
                                queue_length=len(self._queue),
                            )
                        )
            if (
                minute >= last_arrival
                and not self._queue
                and all(d.is_free for d in self._desks)
            ):
                return minute
            minute += 1


if __name__ == "__main__":
    bus = EventBus()
    metrics = WaitTimeMetrics()
    sla = SlaAlertListener()
    audit = AuditLogListener()
    for obs in (metrics, sla, audit):
        bus.subscribe(obs)

    sim = DeskQueueSimulator(bus, desk_count=1, sla_wait_limit=2)
    sim.run(
        [
            GuestArrival("G-01", 0, 4),
            GuestArrival("G-02", 1, 3),
            GuestArrival("G-03", 2, 2),
        ]
    )
    print(
        f"Avg wait: {metrics.average_wait:.2f}m | Peak Q: "
        f"{metrics.peak_queue_length}"
    )
    print(f"SLA alerts ({len(sla.alerts)}):", sla.alerts)
    print(f"Audit events logged: {len(audit.entries)}")
