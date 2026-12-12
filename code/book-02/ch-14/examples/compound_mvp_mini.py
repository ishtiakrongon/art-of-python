"""Mini MVP uniting Observer (Model), Strategy (Policy), and Passive View."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CounterSnapshot:
    count: int
    label: str


class CounterView(Protocol):
    def render(self, snapshot: CounterSnapshot) -> None: ...


class CounterModel:
    def __init__(self) -> None:
        self._count = 0
        self._observers: list[Callable[[CounterSnapshot], None]] = []

    def subscribe(self, fn: Callable[[CounterSnapshot], None]) -> None:
        self._observers.append(fn)

    def increment(self, step: int) -> None:
        self._count += step
        snap = CounterSnapshot(
            self._count, f"Guests checked in: {self._count}"
        )
        for observer in self._observers:
            observer(snap)


class RecordingView:
    def __init__(self) -> None:
        self.snapshots: list[CounterSnapshot] = []

    def render(self, snapshot: CounterSnapshot) -> None:
        self.snapshots.append(snapshot)


class CounterPresenter:
    def __init__(
        self,
        model: CounterModel,
        view: CounterView,
        step_strategy: Callable[[int], int],
    ) -> None:
        self._model = model
        self._view = view
        self._step = step_strategy
        self._model.subscribe(self._view.render)

    def on_add_party(self, party_size: int) -> None:
        self._model.increment(self._step(party_size))


def main() -> None:
    model = CounterModel()
    view = RecordingView()
    presenter = CounterPresenter(model, view, step_strategy=lambda n: n)
    presenter.on_add_party(2)
    presenter.on_add_party(3)
    print(view.snapshots[-1].label)


if __name__ == "__main__":
    main()
