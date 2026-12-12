"""Complete Reference: Pluggable Notification Gateway & Composition Root."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Literal, Protocol


class DeliveryError(Exception):
    """Raised by an adapter when an underlying transport fails."""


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
    suppressed: bool = False


class DeliveryPort(Protocol):
    """Consumer-owned outbound port separating domain policy from I/O."""

    @property
    def channel_name(self) -> str: ...

    def deliver(self, message: AlertMessage) -> str: ...


class NotificationPolicy:
    """Pure domain policy governing quiet-hour suppression and retries."""

    QUIET_START_HOUR = 22
    QUIET_END_HOUR = 7

    def __init__(self, port: DeliveryPort, critical_retries: int = 3) -> None:
        if critical_retries < 1:
            raise ValueError("critical_retries must be at least 1.")
        self._port = port
        self._critical_retries = critical_retries
        self._history: list[DeliveryReceipt] = []

    def dispatch(
        self, message: AlertMessage, hour_24: int = 12
    ) -> DeliveryReceipt:
        if not 0 <= hour_24 <= 23:
            raise ValueError("hour_24 must be between 0 and 23.")
        is_quiet = (
            hour_24 >= self.QUIET_START_HOUR or hour_24 < self.QUIET_END_HOUR
        )
        if message.severity is Severity.INFO and is_quiet:
            receipt = DeliveryReceipt(
                delivery_id="SUPPRESSED",
                channel=self._port.channel_name,
                recipient=message.recipient,
                attempts=0,
                suppressed=True,
            )
            self._history.append(receipt)
            return receipt

        max_attempts = (
            self._critical_retries
            if message.severity is Severity.CRITICAL
            else 1
        )
        last_error: DeliveryError | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                delivery_id = self._port.deliver(message)
                receipt = DeliveryReceipt(
                    delivery_id=delivery_id,
                    channel=self._port.channel_name,
                    recipient=message.recipient,
                    attempts=attempt,
                )
                self._history.append(receipt)
                return receipt
            except DeliveryError as exc:
                last_error = exc
        assert last_error is not None
        raise last_error

    def history(self) -> tuple[DeliveryReceipt, ...]:
        return tuple(self._history)


class InMemoryDeliveryAdapter:
    """Fast, zero-I/O spy adapter for deterministic unit tests."""

    channel_name = "memory"

    def __init__(self) -> None:
        self.delivered: list[AlertMessage] = []

    def deliver(self, message: AlertMessage) -> str:
        self.delivered.append(message)
        return f"mem-{len(self.delivered):04d}"


class ConsoleDeliveryAdapter:
    """Adapter emitting formatted alerts to stdout (or silent buffer)."""

    channel_name = "console"

    def __init__(self, *, echo: bool = True) -> None:
        self._echo = echo
        self._seq = 0
        self.lines: list[str] = []

    def deliver(self, message: AlertMessage) -> str:
        self._seq += 1
        line = (
            f"[{message.severity.upper()}] {message.recipient} | "
            f"{message.subject}: {message.body}"
        )
        self.lines.append(line)
        if self._echo:
            print(line)
        return f"con-{self._seq:04d}"


class FileDeliveryAdapter:
    """Adapter appending UTF-8 lines to a configured log file."""

    channel_name = "file"

    def __init__(self, log_path: Path) -> None:
        self._log_path = log_path
        self._seq = 0

    def deliver(self, message: AlertMessage) -> str:
        self._seq += 1
        delivery_id = f"file-{self._seq:04d}"
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = (
            f"{delivery_id} | {message.severity.upper()} | "
            f"{message.recipient} | {message.subject}: {message.body}\n"
        )
        with self._log_path.open("a", encoding="utf-8") as handle:
            handle.write(entry)
        return delivery_id


class FlakyDeliveryAdapter:
    """Test adapter failing the first N calls before succeeding."""

    channel_name = "flaky"

    def __init__(self, failures_before_success: int) -> None:
        self._remaining_failures = failures_before_success
        self.attempts = 0

    def deliver(self, message: AlertMessage) -> str:
        self.attempts += 1
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise DeliveryError("Transient upstream timeout.")
        return f"flaky-{self.attempts:04d}"


type AdapterMode = Literal["memory", "console", "file"]


def build_notification_service(
    mode: AdapterMode = "memory",
    *,
    log_path: Path | None = None,
    critical_retries: int = 3,
    echo_console: bool = True,
) -> NotificationPolicy:
    """Composition Root: selects and wires concrete adapters in one place."""
    adapter: DeliveryPort
    if mode == "memory":
        adapter = InMemoryDeliveryAdapter()
    elif mode == "console":
        adapter = ConsoleDeliveryAdapter(echo=echo_console)
    elif mode == "file":
        if log_path is None:
            raise ValueError("log_path is required when mode='file'.")
        adapter = FileDeliveryAdapter(log_path)
    else:
        raise ValueError(f"Unsupported adapter mode: {mode!r}")
    return NotificationPolicy(port=adapter, critical_retries=critical_retries)


def render_dispatch_log(receipts: tuple[DeliveryReceipt, ...]) -> str:
    rows = ["NOTIFICATION DISPATCH LOG", "-" * 54]
    for r in receipts:
        state = "SUPPRESSED" if r.suppressed else f"OK ({r.attempts} try)"
        rows.append(
            f"{r.delivery_id:<10} | {r.channel:<7} | "
            f"{r.recipient:<20} | {state}"
        )
    return "\n".join(rows)


def main() -> None:
    service = build_notification_service(mode="console", echo_console=True)
    service.dispatch(
        AlertMessage(
            "ops@sakura-hotel.jp",
            "Nightly Backup",
            "Completed in 4s",
            Severity.INFO,
        ),
        hour_24=23,
    )
    service.dispatch(
        AlertMessage(
            "ops@sakura-hotel.jp",
            "Boiler Pressure",
            "Exceeded 9.2 bar",
            Severity.CRITICAL,
        ),
        hour_24=23,
    )
    print()
    print(render_dispatch_log(service.history()))


if __name__ == "__main__":
    main()
