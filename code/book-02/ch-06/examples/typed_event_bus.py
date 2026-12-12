"""Pythonic Observer: frozen event dataclass + EventBus + Protocol."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class RoomEvent:
    minute: int
    room_number: str
    status: str


class RoomObserver(Protocol):
    def on_event(self, event: RoomEvent) -> None: ...


class RoomEventBus:
    def __init__(self) -> None:
        self._observers: list[RoomObserver] = []

    def subscribe(self, observer: RoomObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: RoomObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event: RoomEvent) -> None:
        # Iterate over a snapshot so mid-broadcast unsubscribe is safe.
        for observer in tuple(self._observers):
            observer.on_event(event)


class StatusPrinter:
    def __init__(self, label: str) -> None:
        self.label = label
        self.seen: list[str] = []

    def on_event(self, event: RoomEvent) -> None:
        msg = f"[{self.label}] t={event.minute:02d} {event.room_number}"
        msg = f"{msg} -> {event.status}"
        self.seen.append(msg)
        print(msg)


if __name__ == "__main__":
    bus = RoomEventBus()
    front_desk = StatusPrinter("FrontDesk")
    housekeeping = StatusPrinter("Housekeeping")
    bus.subscribe(front_desk)
    bus.subscribe(housekeeping)
    bus.publish(RoomEvent(10, "402", "CHECKED_OUT"))
    bus.unsubscribe(housekeeping)
    bus.publish(RoomEvent(15, "402", "READY"))
