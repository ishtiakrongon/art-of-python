"""Consumer-owned DeliveryPort Protocol with two swappable adapters."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Alert:
    recipient: str
    body: str


class DeliveryPort(Protocol):
    """Port owned by the domain core: zero mention of files or SMTP."""

    def send(self, alert: Alert) -> str: ...


class InMemorySpyAdapter:
    """Fast, deterministic fake/spy adapter for unit tests."""

    def __init__(self) -> None:
        self.sent: list[Alert] = []

    def send(self, alert: Alert) -> str:
        self.sent.append(alert)
        return f"mem-{len(self.sent):03d}"


class ConsoleAdapter:
    """Simple stdout adapter for local CLI runs."""

    def __init__(self) -> None:
        self._count = 0

    def send(self, alert: Alert) -> str:
        self._count += 1
        print(f"[CONSOLE -> {alert.recipient}] {alert.body}")
        return f"con-{self._count:03d}"


def dispatch(port: DeliveryPort, alert: Alert) -> str:
    return port.send(alert)


def main() -> None:
    msg = Alert("ops@sakura-hotel.jp", "Boiler #2 pressure spike")
    spy = InMemorySpyAdapter()
    r1 = dispatch(spy, msg)
    r2 = dispatch(ConsoleAdapter(), msg)
    print(f"Receipts: memory={r1}, console={r2}, captured={len(spy.sent)}")


if __name__ == "__main__":
    main()
