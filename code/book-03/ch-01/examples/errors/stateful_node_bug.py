"""Intentional Bug: In-process session dict breaks behind a load balancer."""

from __future__ import annotations


class StatefulApiWorker:
    """Stores login tokens in local RAM instead of a shared store."""

    def __init__(self, node_name: str) -> None:
        self.node_name = node_name
        self._sessions: dict[str, str] = {}  # BUG: process-local state!

    def login(self, token: str, user_id: str) -> str:
        self._sessions[token] = user_id
        return self.node_name

    def get_profile(self, token: str) -> tuple[int, str]:
        user_id = self._sessions.get(token)
        if user_id is None:
            return 401, f"401 Unauthorized on {self.node_name}"
        return 200, f"200 OK ({user_id}) on {self.node_name}"


class RoundRobinLoadBalancer:
    def __init__(self, workers: list[StatefulApiWorker]) -> None:
        self._workers = workers
        self._cursor = 0

    def next_worker(self) -> StatefulApiWorker:
        worker = self._workers[self._cursor % len(self._workers)]
        self._cursor += 1
        return worker


def trigger_bug() -> None:
    """Login hits node-1; the very next request hits node-2 and gets 401!"""
    lb = RoundRobinLoadBalancer(
        [StatefulApiWorker("api-node-1"), StatefulApiWorker("api-node-2")]
    )
    login_node = lb.next_worker().login("tok_9f3a", "alice")
    status, message = lb.next_worker().get_profile("tok_9f3a")
    assert status == 200, (
        f"Stateful session bug! Logged in on {login_node}, "
        f"but next request failed: {message}"
    )


if __name__ == "__main__":
    trigger_bug()
