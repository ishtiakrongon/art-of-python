"""Pytest verification suite for Book 2, Chapter 6 (Observer & Queue Sim)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH06_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH06_DIR / "project"
EXAMPLES_DIR = CH06_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sim_mod = load_module(PROJECT_DIR / "queue_sim.py", "b02_c06_queue_sim")
m1 = load_module(PROJECT_DIR / "m1_events_and_bus.py", "b02_c06_m1")
m2 = load_module(PROJECT_DIR / "m2_deque_simulator.py", "b02_c06_m2")
m3 = load_module(PROJECT_DIR / "m3_observers.py", "b02_c06_m3")
ex_coupled = load_module(
    EXAMPLES_DIR / "coupled_simulator.py", "b02_c06_coupled"
)
ex_bus = load_module(EXAMPLES_DIR / "typed_event_bus.py", "b02_c06_bus")
ex_bugs = load_module(
    EXAMPLES_DIR / "errors" / "observer_lifecycle_bugs.py", "b02_c06_bugs"
)


def test_event_bus_subscribe_unsubscribe_and_snapshot_safety() -> None:
    bus = sim_mod.EventBus()
    seen: list[str] = []

    class SelfRemovingObserver:
        def on_event(self, event: object) -> None:
            seen.append("one-shot")
            bus.unsubscribe(self)

    class SteadyObserver:
        def on_event(self, event: object) -> None:
            seen.append("steady")

    one_shot = SelfRemovingObserver()
    steady = SteadyObserver()
    bus.subscribe(one_shot)
    bus.subscribe(one_shot)  # deduplicated
    bus.subscribe(steady)
    assert bus.subscriber_count == 2

    ev = sim_mod.CheckInEvent(0, sim_mod.EventKind.GUEST_ARRIVED, "G-01")
    bus.publish(ev)
    assert seen == ["one-shot", "steady"]
    assert bus.subscriber_count == 1

    bus.publish(ev)
    assert seen == ["one-shot", "steady", "steady"]

    # Idempotent unsubscribe does not raise.
    bus.unsubscribe(one_shot)
    assert bus.subscriber_count == 1


def test_fifo_ordering_and_exact_wait_times() -> None:
    bus = sim_mod.EventBus()
    metrics = sim_mod.WaitTimeMetrics()
    sla = sim_mod.SlaAlertListener()
    audit = sim_mod.AuditLogListener()
    for obs in (metrics, sla, audit):
        bus.subscribe(obs)

    sim = sim_mod.DeskQueueSimulator(bus, desk_count=1, sla_wait_limit=2)
    clear_minute = sim.run(
        [
            sim_mod.GuestArrival("G-01", arrival_minute=0, service_minutes=4),
            sim_mod.GuestArrival("G-02", arrival_minute=1, service_minutes=3),
            sim_mod.GuestArrival("G-03", arrival_minute=2, service_minutes=2),
        ]
    )
    # G-01: starts 0 (wait 0), ends 4
    # G-02: starts 4 (wait 3 -> SLA!), ends 7
    # G-03: starts 7 (wait 5 -> SLA!), ends 9
    assert clear_minute == 9
    assert metrics.waits == [0, 3, 5]
    assert metrics.completed_count == 3
    assert metrics.peak_queue_length == 2
    assert len(sla.alerts) == 2
    assert len(audit.entries) == 11  # 3 arrive + 3 start + 3 complete + 2 SLA


def test_more_desks_reduce_wait_and_sla_breaches() -> None:
    rush = sim_mod.build_afternoon_rush()
    s1 = sim_mod.run_scenario(rush, desk_count=1, sla_wait_limit=4)
    s2 = sim_mod.run_scenario(rush, desk_count=2, sla_wait_limit=4)
    s3 = sim_mod.run_scenario(rush, desk_count=3, sla_wait_limit=4)

    assert s1.guests_served == s2.guests_served == s3.guests_served == 10
    assert s1.average_wait > s2.average_wait > s3.average_wait
    assert s1.sla_breaches > s2.sla_breaches >= s3.sla_breaches
    table = sim_mod.render_comparison([s1, s2, s3])
    assert "AvgWait" in table
    assert "PeakQ" in table


def test_empty_and_invalid_simulator_inputs() -> None:
    bus = sim_mod.EventBus()
    with pytest.raises(ValueError):
        sim_mod.DeskQueueSimulator(bus, desk_count=0)
    with pytest.raises(ValueError):
        sim_mod.DeskQueueSimulator(bus, desk_count=1, sla_wait_limit=-1)

    sim = sim_mod.DeskQueueSimulator(bus, desk_count=2)
    assert sim.run([]) == 0
    with pytest.raises(ValueError):
        sim.run([sim_mod.GuestArrival("BAD", -1, 2)])
    with pytest.raises(ValueError):
        sim.run([sim_mod.GuestArrival("BAD", 0, 0)])


def test_examples_and_milestones() -> None:
    bus = m1.EventBus()
    assert bus.subscriber_count == 0
    assert (
        m2.DeskQueueSimulator(m2.EventBus(), desk_count=1).run(
            [m2.GuestArrival("G-1", 0, 2)]
        )
        == 2
    )
    assert m3.WaitTimeMetrics().average_wait == 0.0

    coupled = ex_coupled.CoupledSimulator(sla_limit=4)
    coupled.arrive("Hana", 0)
    coupled.serve_next(6)
    assert len(coupled.sla_alerts) == 1

    room_bus = ex_bus.RoomEventBus()
    printer = ex_bus.StatusPrinter("Desk")
    room_bus.subscribe(printer)
    room_bus.publish(ex_bus.RoomEvent(5, "301", "READY"))
    assert len(printer.seen) == 1


def test_debugging_lab_reproduces_both_observer_bugs() -> None:
    # Bug 1: Unsubscribing during live-list iteration skips 'audit' listener!
    skipped_log = ex_bugs.demonstrate_skipped_subscriber_bug()
    assert skipped_log == ["one-shot:GUEST_ARRIVED"]

    # Bug 2: Dropping local ref without unsubscribe still fires phantom event!
    phantom_log = ex_bugs.demonstrate_phantom_listener_bug()
    assert phantom_log == [
        "morning_shift:SHIFT_1_EVENT",
        "morning_shift:SHIFT_2_EVENT",
    ]
