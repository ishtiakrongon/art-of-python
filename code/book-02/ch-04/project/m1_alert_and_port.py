"""Milestone 1: AlertMessage Value Object, Severity Enum & DeliveryPort."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass(frozen=True, slots=True)
class AlertMessage:
    recipient: str
    subject: str
    body: str
    severity: Severity

    def __post_init__(self) -> None:
        if not self.recipient.strip():
            raise ValueError("recipient must not be blank.")
        if not self.subject.strip() or not self.body.strip():
            raise ValueError("subject and body must not be blank.")


@dataclass(frozen=True, slots=True)
class DeliveryReceipt:
    delivery_id: str
    channel: str
    recipient: str
    attempts: int


class DeliveryPort(Protocol):
    """Consumer-owned outbound port for alert delivery transports."""

    @property
    def channel_name(self) -> str: ...

    def deliver(self, message: AlertMessage) -> str: ...


def main() -> None:
    alert = AlertMessage(
        recipient="ops@sakura-hotel.jp",
        subject="Elevator #1 Fault",
        body="Sensor stalled on floor 4.",
        severity=Severity.CRITICAL,
    )
    print(f"[{alert.severity.upper()}] {alert.subject} -> {alert.recipient}")


if __name__ == "__main__":
    main()
