"""Anti-pattern: queue simulator tightly coupled to concrete consumers."""

from __future__ import annotations

from collections import deque


class CoupledSimulator:
    """Hard-codes metrics, SLA alerts, and audit logging inside tick()."""

    def __init__(self, sla_limit: int = 5) -> None:
        self.sla_limit = sla_limit
        self.queue: deque[tuple[str, int]] = deque()
        self.wait_times: list[int] = []
        self.sla_alerts: list[str] = []
        self.audit_log: list[str] = []

    def arrive(self, guest: str, minute: int) -> None:
        self.queue.append((guest, minute))
        self.audit_log.append(f"t={minute:02d} ARRIVED {guest}")

    def serve_next(self, minute: int) -> None:
        if not self.queue:
            return
        guest, arrived_at = self.queue.popleft()
        wait = minute - arrived_at
        # Tightly coupled: adding a 4th consumer forces editing this method!
        self.wait_times.append(wait)
        self.audit_log.append(f"t={minute:02d} SERVED {guest} (wait={wait}m)")
        if wait > self.sla_limit:
            self.sla_alerts.append(
                f"SLA BREACH: {guest} waited {wait}m (> {self.sla_limit}m)"
            )


if __name__ == "__main__":
    sim = CoupledSimulator(sla_limit=4)
    sim.arrive("Hana", 0)
    sim.arrive("Kenji", 1)
    sim.serve_next(2)
    sim.serve_next(7)
    print("Waits:", sim.wait_times)
    print("Alerts:", sim.sla_alerts)
