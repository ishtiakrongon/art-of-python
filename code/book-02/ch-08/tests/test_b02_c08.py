"""Pytest verification suite for Book 2, Chapter 8 (State Pattern)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH08_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH08_DIR / "project"
EXAMPLES_DIR = CH08_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rental_mod = load_module(PROJECT_DIR / "rental_state.py", "b02_c08_rental")
m1 = load_module(
    PROJECT_DIR / "m1_state_protocol_and_context.py", "b02_c08_m1"
)
m2 = load_module(PROJECT_DIR / "m2_checkout_and_inspecting.py", "b02_c08_m2")
m3 = load_module(PROJECT_DIR / "m3_maintenance_and_audit.py", "b02_c08_m3")
ex_spag = load_module(
    EXAMPLES_DIR / "spaghetti_rental.py", "b02_c08_spaghetti"
)
ex_table = load_module(
    EXAMPLES_DIR / "transition_table_vs_objects.py", "b02_c08_table"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "half_mutated_transition_bug.py", "b02_c08_bug"
)


def test_happy_path_full_lifecycle_and_audit() -> None:
    cam = rental_mod.EquipmentRental("CAM-04", "4K Camera")
    assert cam.state_name is rental_mod.StateName.AVAILABLE
    cam.reserve("M-101")
    assert cam.state_name is rental_mod.StateName.RESERVED
    assert cam.borrower_id == "M-101"

    cam.checkout("M-101")
    assert cam.state_name is rental_mod.StateName.CHECKED_OUT
    cam.return_equipment("M-101")
    assert cam.state_name is rental_mod.StateName.INSPECTING
    assert cam.borrower_id is None

    cam.pass_inspection("STAFF-02")
    assert cam.state_name is rental_mod.StateName.AVAILABLE
    assert len(cam.audit_trail) == 4
    assert "Current State: AVAILABLE" in cam.render_audit_trail()


def test_maintenance_branch_blocks_reservations_until_repaired() -> None:
    proj = rental_mod.EquipmentRental("PROJ-07", "Laser Projector")
    proj.reserve("M-101")
    proj.checkout("M-101")
    proj.return_equipment("M-101")
    proj.flag_damage("STAFF-01", "Lamp flicker")
    assert proj.state_name is rental_mod.StateName.MAINTENANCE

    # Cannot reserve or check out while under maintenance!
    with pytest.raises(rental_mod.InvalidStateTransitionError):
        proj.reserve("M-202")
    with pytest.raises(rental_mod.InvalidStateTransitionError):
        proj.pass_inspection("STAFF-01")

    proj.complete_repair("TECH-04", "Installed new lamp")
    assert proj.state_name is rental_mod.StateName.AVAILABLE
    assert proj.audit_trail[-1].note == "Installed new lamp"


def test_guards_leave_state_unchanged_on_permission_failure() -> None:
    cam = rental_mod.EquipmentRental("CAM-04", "4K Camera")
    cam.reserve("M-101")

    # Wrong borrower cannot check out OR cancel, and state stays RESERVED!
    with pytest.raises(PermissionError):
        cam.checkout("M-999")
    assert cam.state_name is rental_mod.StateName.RESERVED
    assert cam.borrower_id == "M-101"
    assert len(cam.audit_trail) == 1

    with pytest.raises(PermissionError):
        cam.cancel_reservation("M-999")
    assert cam.state_name is rental_mod.StateName.RESERVED
    assert cam.borrower_id == "M-101"

    cam.cancel_reservation("M-101")
    assert cam.state_name is rental_mod.StateName.AVAILABLE
    assert cam.borrower_id is None


def test_illegal_transitions_and_blank_inputs_rejected() -> None:
    with pytest.raises(ValueError):
        rental_mod.EquipmentRental("  ", "Camera")

    mic = rental_mod.EquipmentRental("MIC-01", "Condenser Mic")
    with pytest.raises(rental_mod.InvalidStateTransitionError):
        mic.checkout("M-101")
    with pytest.raises(rental_mod.InvalidStateTransitionError):
        mic.complete_repair("TECH-1", "Nothing broke")
    with pytest.raises(ValueError):
        mic.reserve("   ")


def test_examples_and_milestones() -> None:
    g1 = m1.EquipmentRental("CAM-1", "Cam")
    g1.reserve("M-1")
    assert g1.state_name is m1.StateName.RESERVED

    g2 = m2.EquipmentRental("CAM-2", "Cam")
    g2.reserve("M-1")
    g2.checkout("M-1")
    g2.return_equipment("M-1")
    g2.pass_inspection("ST-1")
    assert g2.state_name is m2.StateName.AVAILABLE

    g3 = m3.EquipmentRental("CAM-3", "Cam")
    g3.reserve("M-1")
    g3.checkout("M-1")
    g3.return_equipment("M-1")
    g3.flag_damage("ST-1", "Lens cap cracked")
    g3.complete_repair("T-1", "Replaced cap")
    assert g3.state_name is m3.StateName.AVAILABLE

    spag = ex_spag.SpaghettiRental("CAM-01")
    spag.reserve("M-1")
    spag.checkout("M-1")
    assert spag.status == "checked_out"

    ticket = ex_table.SupportTicket("TK-1")
    assert ticket.apply("publish") is ex_table.TicketStatus.OPEN
    with pytest.raises(ValueError):
        ticket.apply("archive")


def test_debugging_lab_reproduces_half_mutated_state_bug() -> None:
    corrupted_state, err_msg = ex_bug.demonstrate_half_mutated_state()
    assert "M-999" in err_msg
    # Proves the bug: state was corrupted to CHECKED_OUT despite error!
    assert corrupted_state == "CHECKED_OUT"
