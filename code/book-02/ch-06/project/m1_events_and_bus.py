"""Milestone 1: Typed immutable CheckInEvent payloads and safe EventBus."""

from __future__ import annotations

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
    """Immutable domain event pushed from simulator to all observers."""

    minute: int
    kind: EventKind
    guest_id: str
    desk_id: int | None = None
    wait_minutes: int = 0
    queue_length: int = 0


class EventObserver(Protocol):
    """Structural contract for any subscriber to the check-in EventBus."""

    def on_event(self, event: CheckInEvent) -> None: ...


class EventBus:
    """In-process publish/subscribe hub with snapshot iteration safety."""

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


class ConsoleTracer:
    def on_event(self, event: CheckInEvent) -> None:
        print(
            f"t={event.minute:02d} | {event.kind:<17} "
            f"| guest={event.guest_id} | q={event.queue_length}"
        )


if __name__ == "__main__":
    bus = EventBus()
    tracer = ConsoleTracer()
    bus.subscribe(tracer)
    bus.publish(
        CheckInEvent(
            minute=0,
            kind=EventKind.GUEST_ARRIVED,
            guest_id="G-01",
            queue_length=1,
        )
    )
    bus.unsubscribe(tracer)
    print("Subscribers remaining:", bus.subscriber_count)
