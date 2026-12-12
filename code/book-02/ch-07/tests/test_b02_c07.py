"""Pytest verification suite for Book 2, Chapter 7 (Command & Postfix RPN)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH07_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH07_DIR / "project"
EXAMPLES_DIR = CH07_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


rpn_mod = load_module(PROJECT_DIR / "postfix_commands.py", "b02_c07_postfix")
m1 = load_module(PROJECT_DIR / "m1_receiver_and_commands.py", "b02_c07_m1")
m2 = load_module(PROJECT_DIR / "m2_processor_undo_redo.py", "b02_c07_m2")
m3 = load_module(PROJECT_DIR / "m3_macro_command.py", "b02_c07_m3")
ex_irrev = load_module(
    EXAMPLES_DIR / "irreversible_rpn.py", "b02_c07_irreversible"
)
ex_call = load_module(
    EXAMPLES_DIR / "callable_vs_undoable.py", "b02_c07_callable"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "macro_forward_undo_bug.py", "b02_c07_bug"
)


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("3 4 + 2 *", 14),
        ("10 3 -", 7),  # Non-commutative subtraction: 10 - 3, NOT 3 - 10!
        ("20 6 //", 3),  # Non-commutative floor division: 20 // 6
        ("12000 3 * 1500 +", 37500),
        ("5 1 2 + 4 * + 3 -", 14),
        ("-7 2 *", -14),
    ],
)
def test_evaluate_postfix_expressions(expr: str, expected: int) -> None:
    trace = rpn_mod.evaluate_postfix(expr)
    assert trace.value == expected
    assert "Final Result:" in rpn_mod.render_trace(trace)


def test_full_undo_redo_lifecycle_and_redo_clear_on_new_exec() -> None:
    state = rpn_mod.CalculatorState()
    proc = rpn_mod.CommandProcessor()
    for cmd in rpn_mod.parse_postfix_commands("10 3 - 4 *", state):
        proc.execute(cmd)
    assert state.snapshot() == (28,)

    assert proc.undo() is True  # Undo * -> (7, 4)
    assert state.snapshot() == (7, 4)
    assert proc.undo() is True  # Undo push 4 -> (7,)
    assert state.snapshot() == (7,)
    assert proc.undo() is True  # Undo - -> (10, 3)
    assert state.snapshot() == (10, 3)

    assert proc.redo() is True  # Redo - -> (7,)
    assert state.snapshot() == (7,)
    assert proc.can_redo is True

    # Executing a new command clears the stale redo stack!
    proc.execute(rpn_mod.PushValueCommand(state, 5))
    assert proc.can_redo is False
    assert state.snapshot() == (7, 5)


def test_macro_command_reverse_undo_and_atomic_rollback() -> None:
    state = rpn_mod.CalculatorState()
    proc = rpn_mod.CommandProcessor()
    proc.execute(rpn_mod.PushValueCommand(state, 100))

    macro = rpn_mod.MacroCommand(
        "discount_and_double",
        [
            rpn_mod.PushValueCommand(state, 20),
            rpn_mod.BinaryOpCommand(state, "-"),
            rpn_mod.PushValueCommand(state, 2),
            rpn_mod.BinaryOpCommand(state, "*"),
        ],
    )
    proc.execute(macro)
    assert state.snapshot() == (160,)
    assert proc.undo() is True
    assert state.snapshot() == (100,)
    assert proc.redo() is True
    assert state.snapshot() == (160,)

    # Failing macro must roll back all partial pushes atomically!
    failing_macro = rpn_mod.MacroCommand(
        "bad_division",
        [
            rpn_mod.PushValueCommand(state, 0),
            rpn_mod.BinaryOpCommand(state, "//"),
        ],
    )
    with pytest.raises(ZeroDivisionError):
        proc.execute(failing_macro)
    assert state.snapshot() == (160,)


@pytest.mark.parametrize(
    ("expr", "exc_type"),
    [
        ("", rpn_mod.MalformedExpressionError),
        ("3 4", rpn_mod.MalformedExpressionError),
        ("3 foo +", rpn_mod.MalformedExpressionError),
        ("3 +", rpn_mod.StackUnderflowError),
        ("8 0 //", ZeroDivisionError),
    ],
)
def test_postfix_error_guards(expr: str, exc_type: type[Exception]) -> None:
    with pytest.raises(exc_type):
        rpn_mod.evaluate_postfix(expr)


def test_examples_and_milestones() -> None:
    calc1 = m1.CalculatorState()
    m1.PushValueCommand(calc1, 9).execute()
    assert calc1.peek() == 9

    calc2 = m2.CalculatorState()
    proc2 = m2.CommandProcessor()
    proc2.execute(m2.PushValueCommand(calc2, 5))
    assert proc2.undo() is True
    assert calc2.snapshot() == ()

    calc3 = m3.CalculatorState()
    macro3 = m3.MacroCommand(
        "add",
        [
            m3.PushValueCommand(calc3, 2),
            m3.PushValueCommand(calc3, 3),
            m3.BinaryOpCommand(calc3, "+"),
        ],
    )
    macro3.execute()
    assert calc3.snapshot() == (5,)
    macro3.undo()
    assert calc3.snapshot() == ()

    assert ex_irrev.eval_rpn_no_undo("3 4 + 2 *") == 14
    bill = {"total": 5000}
    dc = ex_call.ApplyDiscountCommand(bill, 1000)
    dc.execute()
    assert bill["total"] == 4000
    dc.undo()
    assert bill["total"] == 5000


def test_debugging_lab_forward_macro_undo_crashes_stack() -> None:
    with pytest.raises(IndexError):
        ex_bug.trigger_forward_undo_corruption()
