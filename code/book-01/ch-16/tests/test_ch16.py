"""Pytest verification suite for Book 1, Chapter 16 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH16_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH16_DIR / "project"
EXAMPLES_DIR = CH16_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ex_stack = load_module(EXAMPLES_DIR / "generic_stack.py", "b01_c16_ex_stack")
ex_queue = load_module(EXAMPLES_DIR / "generic_queue.py", "b01_c16_ex_queue")
ex_bench = load_module(
    EXAMPLES_DIR / "list_vs_deque_bench.py", "b01_c16_ex_bench"
)
ex_sll = load_module(EXAMPLES_DIR / "singly_linked_list.py", "b01_c16_ex_sll")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "stale_redo_bug.py", "b01_c16_ex_bug"
)
m1 = load_module(PROJECT_DIR / "m1_stack_adt.py", "b01_c16_m1")
m2 = load_module(PROJECT_DIR / "m2_edit_commands.py", "b01_c16_m2")
editor_mod = load_module(PROJECT_DIR / "editor.py", "b01_c16_editor")


def test_generic_stack_lifo_and_empty_guards() -> None:
    stack = ex_stack.Stack()
    assert stack.is_empty() is True
    assert not stack
    assert len(stack) == 0

    with pytest.raises(IndexError):
        stack.pop()
    with pytest.raises(IndexError):
        stack.peek()

    stack.push("first")
    stack.push("second")
    assert stack.peek() == "second"
    assert len(stack) == 2
    assert bool(stack) is True
    assert stack.pop() == "second"
    assert stack.pop() == "first"
    assert stack.is_empty() is True


def test_generic_queue_fifo_and_empty_guards() -> None:
    queue = ex_queue.Queue()
    assert queue.is_empty() is True
    with pytest.raises(IndexError):
        queue.dequeue()
    with pytest.raises(IndexError):
        queue.peek()

    queue.enqueue(10)
    queue.enqueue(20)
    queue.enqueue(30)
    assert queue.peek() == 10
    assert len(queue) == 3
    assert queue.dequeue() == 10
    assert queue.dequeue() == 20
    assert queue.dequeue() == 30
    assert not queue


def test_singly_linked_list_operations() -> None:
    linked = ex_sll.SinglyLinkedList()
    with pytest.raises(IndexError):
        linked.pop_front()

    linked.prepend("c")
    linked.prepend("b")
    linked.prepend("a")
    assert len(linked) == 3
    assert list(linked) == ["a", "b", "c"]
    assert linked.contains("b") is True
    assert linked.contains("z") is False
    assert linked.pop_front() == "a"
    assert list(linked) == ["b", "c"]


def test_benchmark_helpers_run_cleanly() -> None:
    t_list = ex_bench.drain_list_from_front(200)
    t_deque = ex_bench.drain_deque_from_front(200)
    assert t_list >= 0.0
    assert t_deque >= 0.0


def test_editor_insert_delete_undo_redo_lifecycle() -> None:
    ed = editor_mod.TextEditor()
    assert ed.text == ""
    assert ed.can_undo is False
    assert ed.can_redo is False

    ed.insert("Hello ")
    ed.insert("Tokyo!")
    assert ed.text == "Hello Tokyo!"
    assert ed.undo_depth == 2
    assert ed.redo_depth == 0

    ed.delete_last(1)
    assert ed.text == "Hello Tokyo"
    assert ed.undo_depth == 3

    undone = ed.undo()
    assert undone.before == "Hello Tokyo!"
    assert ed.text == "Hello Tokyo!"
    assert ed.undo_depth == 2
    assert ed.redo_depth == 1

    redone = ed.redo()
    assert redone.after == "Hello Tokyo"
    assert ed.text == "Hello Tokyo"
    assert ed.undo_depth == 3
    assert ed.redo_depth == 0


def test_editor_branch_invalidation_clears_redo_stack() -> None:
    ed = editor_mod.TextEditor()
    ed.insert("Hello ")
    ed.insert("Tokyo")
    ed.undo()
    assert ed.text == "Hello "
    assert ed.can_redo is True

    # New edit branches history -> redo stack MUST be cleared
    ed.insert("Kyoto")
    assert ed.text == "Hello Kyoto"
    assert ed.can_redo is False
    assert ed.redo_depth == 0

    with pytest.raises(IndexError, match="Nothing to redo"):
        ed.redo()


def test_editor_validation_and_empty_stack_guards() -> None:
    ed = editor_mod.TextEditor("abc")

    with pytest.raises(IndexError, match="Nothing to undo"):
        ed.undo()
    with pytest.raises(IndexError, match="Nothing to redo"):
        ed.redo()
    with pytest.raises(ValueError, match="empty"):
        ed.insert("")
    with pytest.raises(ValueError, match="positive"):
        ed.delete_last(0)
    with pytest.raises(ValueError, match="positive"):
        ed.delete_last(-2)
    with pytest.raises(ValueError, match="Cannot delete 5"):
        ed.delete_last(5)

    # Failed operations must never mutate text or history stacks
    assert ed.text == "abc"
    assert ed.undo_depth == 0
    assert ed.redo_depth == 0


def test_milestones_work_independently() -> None:
    s = m1.Stack()
    s.push(42)
    assert s.peek() == 42
    assert s.pop() == 42

    ed2 = m2.TextEditor()
    ed2.insert("Draft ")
    ed2.insert("v1")
    ed2.undo()
    assert ed2.text == "Draft "


def test_debugging_lab_stale_redo_bug_corrupts_history() -> None:
    with pytest.raises(AssertionError, match="History corrupted"):
        ex_bug.trigger_bug()
