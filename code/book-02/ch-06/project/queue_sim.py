"""Complete Reference: Hotel Check-In Queue Simulator (Chapter 6)."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class EventKind(StrEnum):
    """Lifecycle events emitted by the discrete-event check-in simulator."""

    GUEST_ARRIVED = "GUEST_ARRIVED"
    SERVICE_STARTED = "SERVICE_STARTED"
    SERVICE_COMPLETED = "SERVICE_COMPLETED"
    SLA_BREACHED = "SLA_BREACHED"


@dataclass(frozen=True, slots=True)
class CheckInEvent:
    """Immutable snapshot pushed to observers via EventBus."""

    minute: int
    kind: EventKind
    guest_id: str
    desk_id: int | None = None
    wait_minutes: int = 0
    queue_length: int = 0


class EventObserver(Protocol):
    """Structural Observer contract for check-in event consumers."""

    def on_event(self, event: CheckInEvent) -> None: ...


class EventBus:
    """Thread-safe-style snapshot dispatcher for Observer subscriptions."""

    def __init__(self) -> None:
        self._observers: list[EventObserver] = []

    @property
    def subscriber_count(self) -> int:
        return len(self._observers)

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
    """Deterministic arrival schedule record for one hotel guest."""

    guest_id: str
    arrival_minute: int
    service_minutes: int


@dataclass(slots=True)
class ServiceDesk:
    """Mutable state of one front-desk clerk slot."""

    desk_id: int
    current_guest: GuestArrival | None = None
    remaining_minutes: int = 0

    @property
    def is_free(self) -> bool:
        return self.current_guest is None


class WaitTimeMetrics:
    """Observer computing average wait, max wait, and peak queue length."""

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
    """Observer collecting SLA breach alerts above the wait threshold."""

    def __init__(self) -> None:
        self.alerts: list[str] = []

    def on_event(self, event: CheckInEvent) -> None:
        if event.kind is EventKind.SLA_BREACHED:
            self.alerts.append(
                f"t={event.minute:02d} | {event.guest_id} waited "
                f"{event.wait_minutes}m (Desk {event.desk_id})"
            )


class AuditLogListener:
    """Observer recording every emitted event in chronological order."""

    def __init__(self) -> None:
        self.entries: list[str] = []

    def on_event(self, event: CheckInEvent) -> None:
        desk = f"D{event.desk_id}" if event.desk_id is not None else "--"
        self.entries.append(
            f"t={event.minute:02d} | {event.kind:<17} "
            f"| {event.guest_id} | {desk} | q={event.queue_length}"
        )


class DeskQueueSimulator:
    """FIFO deque discrete-event simulator decoupled via EventBus."""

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
        if not arrivals:
            return 0
        by_minute: dict[int, list[GuestArrival]] = {}
        last_arrival = 0
        for guest in arrivals:
            if guest.arrival_minute < 0 or guest.service_minutes <= 0:
                raise ValueError(
                    f"Invalid guest schedule for {guest.guest_id}."
                )
            by_minute.setdefault(guest.arrival_minute, []).append(guest)
            last_arrival = max(last_arrival, guest.arrival_minute)

        minute = 0
        while True:
            self._complete_finished_desks(minute)
            self._enqueue_arrivals(minute, by_minute.get(minute, ()))
            self._assign_free_desks(minute)

            all_idle = all(desk.is_free for desk in self._desks)
            if minute >= last_arrival and not self._queue and all_idle:
                return minute
            minute += 1

    def _complete_finished_desks(self, minute: int) -> None:
        for desk in self._desks:
            if desk.current_guest is not None:
                desk.remaining_minutes -= 1
                if desk.remaining_minutes == 0:
                    done = desk.current_guest
                    desk.current_guest = None
                    self._bus.publish(
                        CheckInEvent(
                            minute=minute,
                            kind=EventKind.SERVICE_COMPLETED,
                            guest_id=done.guest_id,
                            desk_id=desk.desk_id,
                            queue_length=len(self._queue),
                        )
                    )

    def _enqueue_arrivals(
        self, minute: int, guests: Sequence[GuestArrival]
    ) -> None:
        for guest in guests:
            self._queue.append(guest)
            self._bus.publish(
                CheckInEvent(
                    minute=minute,
                    kind=EventKind.GUEST_ARRIVED,
                    guest_id=guest.guest_id,
                    queue_length=len(self._queue),
                )
            )

    def _assign_free_desks(self, minute: int) -> None:
        for desk in self._desks:
            if desk.is_free and self._queue:
                nxt = self._queue.popleft()
                wait = minute - nxt.arrival_minute
                desk.current_guest = nxt
                desk.remaining_minutes = nxt.service_minutes
                self._bus.publish(
                    CheckInEvent(
                        minute=minute,
                        kind=EventKind.SERVICE_STARTED,
                        guest_id=nxt.guest_id,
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
                            guest_id=nxt.guest_id,
                            desk_id=desk.desk_id,
                            wait_minutes=wait,
                            queue_length=len(self._queue),
                        )
                    )


@dataclass(frozen=True, slots=True)
class SimulationSummary:
    desk_count: int
    guests_served: int
    clear_minute: int
    average_wait: float
    max_wait: int
    peak_queue: int
    sla_breaches: int
    audit_events: int


def run_scenario(
    arrivals: Sequence[GuestArrival],
    desk_count: int,
    sla_wait_limit: int = 4,
) -> SimulationSummary:
    """Wire fresh bus + observers, execute simulation, and clean up."""
    bus = EventBus()
    metrics = WaitTimeMetrics()
    sla = SlaAlertListener()
    audit = AuditLogListener()
    for obs in (metrics, sla, audit):
        bus.subscribe(obs)

    sim = DeskQueueSimulator(
        bus, desk_count=desk_count, sla_wait_limit=sla_wait_limit
    )
    clear_minute = sim.run(arrivals)

    for obs in (metrics, sla, audit):
        bus.unsubscribe(obs)

    return SimulationSummary(
        desk_count=desk_count,
        guests_served=metrics.completed_count,
        clear_minute=clear_minute,
        average_wait=metrics.average_wait,
        max_wait=metrics.max_wait,
        peak_queue=metrics.peak_queue_length,
        sla_breaches=len(sla.alerts),
        audit_events=len(audit.entries),
    )


def render_comparison(summaries: Sequence[SimulationSummary]) -> str:
    header = (
        f"{'Desks':>5} | {'Guests':>6} | {'Clear(m)':>8} | {'AvgWait':>7} "
        f"| {'MaxWait':>7} | {'PeakQ':>5} | {'SLA':>3} | {'Events':>6}"
    )
    lines = [header, "-" * len(header)]
    for s in summaries:
        lines.append(
            f"{s.desk_count:>5} | {s.guests_served:>6} | {s.clear_minute:>8} "
            f"| {s.average_wait:>6.2f}m | {s.max_wait:>6}m "
            f"| {s.peak_queue:>5} | {s.sla_breaches:>3} | {s.audit_events:>6}"
        )
    return "\n".join(lines)


def build_afternoon_rush() -> list[GuestArrival]:
    """Deterministic 15:00 shuttle-bus check-in rush (10 guests)."""
    return [
        GuestArrival("G-01", arrival_minute=0, service_minutes=4),
        GuestArrival("G-02", arrival_minute=0, service_minutes=5),
        GuestArrival("G-03", arrival_minute=1, service_minutes=4),
        GuestArrival("G-04", arrival_minute=1, service_minutes=3),
        GuestArrival("G-05", arrival_minute=2, service_minutes=5),
        GuestArrival("G-06", arrival_minute=2, service_minutes=4),
        GuestArrival("G-07", arrival_minute=4, service_minutes=3),
        GuestArrival("G-08", arrival_minute=5, service_minutes=4),
        GuestArrival("G-09", arrival_minute=6, service_minutes=3),
        GuestArrival("G-10", arrival_minute=8, service_minutes=4),
    ]


def main() -> None:
    rush = build_afternoon_rush()
    summaries = [
        run_scenario(rush, desk_count=1, sla_wait_limit=4),
        run_scenario(rush, desk_count=2, sla_wait_limit=4),
        run_scenario(rush, desk_count=3, sla_wait_limit=4),
    ]
    print(render_comparison(summaries))


if __name__ == "__main__":
    main()
