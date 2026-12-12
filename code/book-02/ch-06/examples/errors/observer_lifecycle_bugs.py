"""Intentional Debugging Lab bugs: phantom listener & mutating during loop."""

from __future__ import annotations

from typing import Protocol


class Listener(Protocol):
    def handle(self, message: str) -> None: ...


class UnsafeEventBus:
    """BUG: Iterates over live list instead of a snapshot during publish()."""

    def __init__(self) -> None:
        self.listeners: list[Listener] = []

    def subscribe(self, listener: Listener) -> None:
        self.listeners.append(listener)

    def unsubscribe(self, listener: Listener) -> None:
        self.listeners.remove(listener)

    def publish(self, message: str) -> None:
        # BUG: If a listener unsubscribes inside handle(), the list shifts left
        # and Python silently skips the immediately following listener!
        for listener in self.listeners:
            listener.handle(message)


class OneShotListener:
    def __init__(self, bus: UnsafeEventBus, log: list[str]) -> None:
        self.bus = bus
        self.log = log

    def handle(self, message: str) -> None:
        self.log.append(f"one-shot:{message}")
        self.bus.unsubscribe(self)


class PersistentListener:
    def __init__(self, name: str, log: list[str]) -> None:
        self.name = name
        self.log = log

    def handle(self, message: str) -> None:
        self.log.append(f"{self.name}:{message}")


def demonstrate_skipped_subscriber_bug() -> list[str]:
    """Second listener is silently skipped when first unsubscribes."""
    bus = UnsafeEventBus()
    log: list[str] = []
    bus.subscribe(OneShotListener(bus, log))
    bus.subscribe(PersistentListener("audit", log))
    bus.publish("GUEST_ARRIVED")
    return log


def demonstrate_phantom_listener_bug() -> list[str]:
    """Retired shift monitor keeps receiving events because it never unsub."""
    bus = UnsafeEventBus()
    retired_log: list[str] = []
    retired = PersistentListener("morning_shift", retired_log)
    bus.subscribe(retired)
    bus.publish("SHIFT_1_EVENT")
    # Developer drops local variable `retired` without calling unsubscribe():
    del retired
    # Bus still holds a strong reference -> phantom callback fires!
    bus.publish("SHIFT_2_EVENT")
    return retired_log


if __name__ == "__main__":
    print("Skipped-listener log:", demonstrate_skipped_subscriber_bug())
    print("Phantom-listener log:", demonstrate_phantom_listener_bug())
