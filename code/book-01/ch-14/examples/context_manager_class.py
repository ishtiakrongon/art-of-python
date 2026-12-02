"""Class-based Context Manager guaranteeing cleanup even on exceptions."""

from types import TracebackType


class ManagedConnection:
    """Simulated resource proving __exit__ runs on normal and error exits."""

    def __init__(self, target: str) -> None:
        self.target = target
        self.is_open = False
        self.events: list[str] = []

    def __enter__(self) -> ManagedConnection:
        self.is_open = True
        self.events.append(f"OPEN {self.target}")
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> bool:
        self.is_open = False
        status = "ERROR" if exc_type is not None else "OK"
        self.events.append(f"CLOSE {self.target} ({status})")
        # Return False so any real exception propagates instead of hiding!
        return False


if __name__ == "__main__":
    conn = ManagedConnection("inventory.db")
    with conn as active:
        active.events.append("QUERY items")
    print("Normal exit:", conn.events, "| open?", conn.is_open)
