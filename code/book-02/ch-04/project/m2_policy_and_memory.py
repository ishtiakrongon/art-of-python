"""Milestone 2: Pure NotificationPolicy (retries + quiet hours) & Spy."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class DeliveryError(Exception):
    """Raised by an adapter when an external transport fails."""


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


@dataclass(frozen=True, slots=True)
class DeliveryReceipt:
    delivery_id: str
    channel: str
    recipient: str
    attempts: int
    suppressed: bool = False


class DeliveryPort(Protocol):
    @property
    def channel_name(self) -> str: ...

    def deliver(self, message: AlertMessage) -> str: ...


class InMemoryDeliveryAdapter:
    """Deterministic spy adapter storing every delivered message."""

    channel_name = "memory"

    def __init__(self) -> None:
        self.delivered: list[AlertMessage] = []

    def deliver(self, message: AlertMessage) -> str:
        self.delivered.append(message)
        return f"mem-{len(self.delivered):04d}"


class NotificationPolicy:
    """Pure domain policy: zero I/O imports, depends only on DeliveryPort."""

    QUIET_START = 22
    QUIET_END = 7

    def __init__(self, port: DeliveryPort, critical_retries: int = 3) -> None:
        if critical_retries < 1:
            raise ValueError("critical_retries must be at least 1.")
        self._port = port
        self._critical_retries = critical_retries

    def dispatch(
        self, message: AlertMessage, hour_24: int = 12
    ) -> DeliveryReceipt:
        if not 0 <= hour_24 <= 23:
            raise ValueError("hour_24 must be 0..23.")
        is_quiet = hour_24 >= self.QUIET_START or hour_24 < self.QUIET_END
        if message.severity is Severity.INFO and is_quiet:
            return DeliveryReceipt(
                delivery_id="SUPPRESSED",
                channel=self._port.channel_name,
                recipient=message.recipient,
                attempts=0,
                suppressed=True,
            )

        max_attempts = (
            self._critical_retries
            if message.severity is Severity.CRITICAL
            else 1
        )
        last_error: DeliveryError | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                delivery_id = self._port.deliver(message)
                return DeliveryReceipt(
                    delivery_id=delivery_id,
                    channel=self._port.channel_name,
                    recipient=message.recipient,
                    attempts=attempt,
                )
            except DeliveryError as exc:
                last_error = exc
        assert last_error is not None
        raise last_error


def main() -> None:
    spy = InMemoryDeliveryAdapter()
    policy = NotificationPolicy(port=spy)
    r1 = policy.dispatch(
        AlertMessage("ops@hotel.jp", "Backup OK", "Done", Severity.INFO),
        hour_24=23,
    )
    r2 = policy.dispatch(
        AlertMessage("ops@hotel.jp", "Water Leak", "B1", Severity.CRITICAL),
        hour_24=23,
    )
    print(f"INFO @23h: suppressed={r1.suppressed}")
    print(f"CRIT @23h: id={r2.delivery_id}, attempts={r2.attempts}")


if __name__ == "__main__":
    main()
