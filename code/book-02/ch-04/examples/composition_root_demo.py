"""Composition Root: wiring concrete adapters ONCE at startup."""

from dataclasses import dataclass
from typing import Literal, Protocol


class DeliveryPort(Protocol):
    def send(self, recipient: str, body: str) -> str: ...


class MemoryAdapter:
    def __init__(self) -> None:
        self.records: list[tuple[str, str]] = []

    def send(self, recipient: str, body: str) -> str:
        self.records.append((recipient, body))
        return f"mem-{len(self.records)}"


class PrefixConsoleAdapter:
    def __init__(self, prefix: str = "PROD") -> None:
        self._prefix = prefix
        self._seq = 0

    def send(self, recipient: str, body: str) -> str:
        self._seq += 1
        print(f"[{self._prefix}] -> {recipient}: {body}")
        return f"cli-{self._seq}"


@dataclass(slots=True)
class AlertService:
    """Pure domain service: receives its port via constructor injection."""

    port: DeliveryPort

    def send_incident(self, recipient: str, body: str) -> str:
        if not recipient.strip() or not body.strip():
            raise ValueError("recipient and body must not be blank.")
        return self.port.send(recipient.strip(), body.strip())


def build_alert_service(
    mode: Literal["memory", "console"] = "memory",
) -> AlertService:
    """Single Composition Root selecting and wiring the concrete adapter."""
    if mode == "memory":
        return AlertService(port=MemoryAdapter())
    return AlertService(port=PrefixConsoleAdapter(prefix="DESK"))


def main() -> None:
    svc = build_alert_service("console")
    receipt = svc.send_incident("duty@sakura-hotel.jp", "Chiller alert")
    print(f"Dispatched with receipt: {receipt}")


if __name__ == "__main__":
    main()
