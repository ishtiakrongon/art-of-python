"""Milestone 2: FIFO deque DeskQueueSimulator publishing lifecycle events."""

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


class DeskQueueSimulator:
    """Discrete-event FIFO queue simulator decoupled via EventBus."""

    def __init__(
        self,
        bus: EventBus,
        desk_count: int,
        sla_wait_limit: int = 4,
    ) -> None:
        if desk_count <= 0:
            raise ValueError("desk_count must be positive.")
        if sla_wait_limit < 0:
            raise ValueError("sla_wait_limit must be non-negative.")
        self._bus = bus
        self._desks = [ServiceDesk(i + 1) for i in range(desk_count)]
        self._sla_wait_limit = sla_wait_limit
        self._queue: deque[GuestArrival] = deque()

    def run(self, arrivals: Sequence[GuestArrival]) -> int:
        """Advance clock minute by minute until all guests finish service."""
        by_minute: dict[int, list[GuestArrival]] = {}
        last_arrival = 0
        for guest in arrivals:
            if guest.arrival_minute < 0 or guest.service_minutes <= 0:
                raise ValueError("Invalid arrival or service duration.")
            by_minute.setdefault(guest.arrival_minute, []).append(guest)
            last_arrival = max(last_arrival, guest.arrival_minute)

        minute = 0
        while True:
            # 1. Finish any active check-ins whose timer reached zero.
            for desk in self._desks:
                if desk.current_guest is not None:
                    desk.remaining_minutes -= 1
                    if desk.remaining_minutes == 0:
                        finished = desk.current_guest
                        desk.current_guest = None
                        self._bus.publish(
                            CheckInEvent(
                                minute=minute,
                                kind=EventKind.SERVICE_COMPLETED,
                                guest_id=finished.guest_id,
                                desk_id=desk.desk_id,
                                queue_length=len(self._queue),
                            )
                        )

            # 2. Enqueue new arrivals at the current minute (O(1) append).
            for guest in by_minute.get(minute, ()):
                self._queue.append(guest)
                self._bus.publish(
                    CheckInEvent(
                        minute=minute,
                        kind=EventKind.GUEST_ARRIVED,
                        guest_id=guest.guest_id,
                        queue_length=len(self._queue),
                    )
                )

            # 3. Assign waiting guests FIFO (O(1) popleft) to free desks.
            for desk in self._desks:
                if desk.is_free and self._queue:
                    next_guest = self._queue.popleft()
                    wait = minute - next_guest.arrival_minute
                    desk.current_guest = next_guest
                    desk.remaining_minutes = next_guest.service_minutes
                    self._bus.publish(
                        CheckInEvent(
                            minute=minute,
                            kind=EventKind.SERVICE_STARTED,
                            guest_id=next_guest.guest_id,
                            desk_id=desk.desk_id,
                            wait_minutes=wait,
                            queue_length=len(self._queue),
                        )
                    )
                    if wait > self._sla_wait_limit:
                        self._bus.publish(
                            CheckInEvent(
                                minute=minute,
                                kind=EventKind.SLA_BREACHED,
                                guest_id=next_guest.guest_id,
                                desk_id=desk.desk_id,
                                wait_minutes=wait,
                                queue_length=len(self._queue),
                            )
                        )

            all_idle = all(desk.is_free for desk in self._desks)
            if minute >= last_arrival and not self._queue and all_idle:
                return minute
            minute += 1


class EventPrinter:
    def on_event(self, event: CheckInEvent) -> None:
        desk = f"D{event.desk_id}" if event.desk_id is not None else "--"
        print(
            f"t={event.minute:02d} | {event.kind:<17} "
            f"| {event.guest_id} | {desk} | wait={event.wait_minutes}m"
        )


if __name__ == "__main__":
    bus = EventBus()
    bus.subscribe(EventPrinter())
    sim = DeskQueueSimulator(bus, desk_count=1, sla_wait_limit=2)
    finished_at = sim.run(
        [
            GuestArrival("G-01", arrival_minute=0, service_minutes=3),
            GuestArrival("G-02", arrival_minute=1, service_minutes=2),
        ]
    )
    print(f"Lobby clear at minute {finished_at}")
