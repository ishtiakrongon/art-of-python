"""Pytest policy & shared adapter contract suite for Book II, Chapter 4."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH04_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH04_DIR / "project"
EXAMPLES_DIR = CH04_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


gw = load_module(PROJECT_DIR / "gateway.py", "b02_c04_gateway")
m1 = load_module(PROJECT_DIR / "m1_alert_and_port.py", "b02_c04_m1")
m2 = load_module(PROJECT_DIR / "m2_policy_and_memory.py", "b02_c04_m2")
m3 = load_module(PROJECT_DIR / "m3_file_adapter.py", "b02_c04_m3")
ex_coupled = load_module(
    EXAMPLES_DIR / "coupled_alert_before.py", "b02_c04_ex_coupled"
)
ex_port = load_module(
    EXAMPLES_DIR / "port_and_adapters_demo.py", "b02_c04_ex_port"
)
ex_root = load_module(
    EXAMPLES_DIR / "composition_root_demo.py", "b02_c04_ex_root"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "hardcoded_io_coupling_bug.py", "b02_c04_ex_bug"
)


@pytest.mark.parametrize("adapter_kind", ["memory", "console", "file"])
def test_shared_delivery_port_contract(
    adapter_kind: str, tmp_path: Path
) -> None:
    """Every DeliveryPort adapter must satisfy identical behavioral rules."""
    if adapter_kind == "memory":
        adapter = gw.InMemoryDeliveryAdapter()
    elif adapter_kind == "console":
        adapter = gw.ConsoleDeliveryAdapter(echo=False)
    else:
        adapter = gw.FileDeliveryAdapter(tmp_path / "contract.log")

    msg1 = gw.AlertMessage(
        "ops@hotel.jp", "Disk 85%", "Host A", gw.Severity.WARNING
    )
    msg2 = gw.AlertMessage(
        "ops@hotel.jp", "Disk 95%", "Host A", gw.Severity.CRITICAL
    )

    id1 = adapter.deliver(msg1)
    id2 = adapter.deliver(msg2)

    assert isinstance(adapter.channel_name, str) and adapter.channel_name
    assert isinstance(id1, str) and id1
    assert isinstance(id2, str) and id2
    assert id1 != id2


def test_quiet_hours_suppresses_info_but_delivers_warning_and_critical() -> (
    None
):
    spy = gw.InMemoryDeliveryAdapter()
    policy = gw.NotificationPolicy(port=spy)

    info_msg = gw.AlertMessage(
        "ops@hotel.jp", "Digest", "All ok", gw.Severity.INFO
    )
    crit_msg = gw.AlertMessage(
        "ops@hotel.jp", "Fire Panel", "Floor 3", gw.Severity.CRITICAL
    )

    r_info = policy.dispatch(info_msg, hour_24=23)
    assert r_info.suppressed is True
    assert r_info.attempts == 0
    assert spy.delivered == []

    r_crit = policy.dispatch(crit_msg, hour_24=23)
    assert r_crit.suppressed is False
    assert r_crit.attempts == 1
    assert spy.delivered == [crit_msg]


def test_critical_retries_while_warning_fails_fast() -> None:
    flaky_crit = gw.FlakyDeliveryAdapter(failures_before_success=2)
    policy_crit = gw.NotificationPolicy(port=flaky_crit, critical_retries=3)
    crit = gw.AlertMessage(
        "ops@hotel.jp", "Outage", "Power lost", gw.Severity.CRITICAL
    )

    receipt = policy_crit.dispatch(crit, hour_24=14)
    assert receipt.attempts == 3
    assert flaky_crit.attempts == 3

    flaky_warn = gw.FlakyDeliveryAdapter(failures_before_success=1)
    policy_warn = gw.NotificationPolicy(port=flaky_warn, critical_retries=3)
    warn = gw.AlertMessage(
        "ops@hotel.jp", "Latency", "Slow DB", gw.Severity.WARNING
    )
    with pytest.raises(gw.DeliveryError):
        policy_warn.dispatch(warn, hour_24=14)
    assert flaky_warn.attempts == 1


def test_composition_root_wiring_modes_and_file_output(
    tmp_path: Path,
) -> None:
    log_path = tmp_path / "logs" / "alerts.log"
    svc = gw.build_notification_service("file", log_path=log_path)
    msg = gw.AlertMessage(
        "ops@hotel.jp", "Chiller", "High temp", gw.Severity.WARNING
    )
    receipt = svc.dispatch(msg, hour_24=10)
    assert receipt.channel == "file"
    assert "Chiller" in log_path.read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="log_path"):
        gw.build_notification_service("file")

    log_str = gw.render_dispatch_log(svc.history())
    assert "NOTIFICATION DISPATCH LOG" in log_str


def test_examples_and_milestones(tmp_path: Path) -> None:
    coupled = ex_coupled.CoupledAlertService(tmp_path / "coupled.log")
    assert coupled.notify("warning", "ops@hotel.jp", "Hi") is True

    spy = ex_port.InMemorySpyAdapter()
    assert ex_port.dispatch(spy, ex_port.Alert("a@b.jp", "Hi")) == "mem-001"

    root_svc = ex_root.build_alert_service("memory")
    assert root_svc.send_incident("a@b.jp", "Ping") == "mem-1"

    assert (
        m1.AlertMessage("a@b.jp", "Sub", "Body", m1.Severity.INFO).severity
        == "info"
    )
    p2 = m2.NotificationPolicy(m2.InMemoryDeliveryAdapter())
    assert (
        p2.dispatch(
            m2.AlertMessage("a@b.jp", "S", "B", m2.Severity.INFO), hour_24=23
        ).suppressed
        is True
    )

    f3 = m3.FileDeliveryAdapter(tmp_path / "m3.log")
    assert (
        f3.deliver(m3.AlertMessage("a@b.jp", "S", "B", m3.Severity.WARNING))
        == "file-0001"
    )


def test_debugging_lab_hardcoded_io_pollutes_disk(tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match="polluted real disk"):
        ex_bug.trigger_bug(tmp_path)
