"""Before Ports & Adapters: Domain policy tangled with concrete file I/O."""

from pathlib import Path


class CoupledAlertService:
    """Mixes severity rules directly with filesystem writes."""

    def __init__(self, log_path: Path) -> None:
        self._log_path = log_path

    def notify(self, severity: str, recipient: str, body: str) -> bool:
        if severity == "info" and not recipient:
            return False
        # Tangled concrete transport: tests must touch real disk!
        line = f"[{severity.upper()}] to={recipient} | {body}\n"
        with self._log_path.open("a", encoding="utf-8") as handle:
            handle.write(line)
        return True


def main() -> None:
    print("CoupledAlertService hardcodes Path.open() inside notify().")
    print("Every unit test must touch disk or monkeypatch built-ins.")


if __name__ == "__main__":
    main()
