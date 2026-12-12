"""Milestone 3: Adding FileDeliveryAdapter & ConsoleDeliveryAdapter."""

import tempfile
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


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


class ConsoleDeliveryAdapter:
    """Adapter writing formatted alerts to stdout (or injected writer)."""

    channel_name = "console"

    def __init__(self) -> None:
        self._seq = 0
        self.lines: list[str] = []

    def deliver(self, message: AlertMessage) -> str:
        self._seq += 1
        line = (
            f"[{message.severity.upper()}] {message.recipient} | "
            f"{message.subject}: {message.body}"
        )
        self.lines.append(line)
        print(line)
        return f"con-{self._seq:04d}"


class FileDeliveryAdapter:
    """Adapter appending UTF-8 alert lines to a configured pathlib.Path."""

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


def main() -> None:
    msg = AlertMessage(
        "ops@sakura-hotel.jp", "Chiller Alert", "Temp 18C", Severity.WARNING
    )
    with tempfile.TemporaryDirectory() as tmp:
        log_file = Path(tmp) / "alerts.log"
        adapter = FileDeliveryAdapter(log_file)
        delivery_id = adapter.deliver(msg)
        text = log_file.read_text(encoding="utf-8").strip()
        print(f"Wrote {delivery_id} -> {text}")


if __name__ == "__main__":
    main()
