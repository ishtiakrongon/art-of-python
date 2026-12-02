"""Pytest verification suite for Book 1, Chapter 17 (examples & project)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH17_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH17_DIR / "project"
EXAMPLES_DIR = CH17_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ex_tree = load_module(EXAMPLES_DIR / "tree_traversals.py", "b01_c17_ex_tree")
ex_heap = load_module(
    EXAMPLES_DIR / "priority_heap_demo.py", "b01_c17_ex_heap"
)
ex_graph = load_module(EXAMPLES_DIR / "graph_bfs_dfs.py", "b01_c17_ex_graph")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "heap_tiebreaker_bug.py", "b01_c17_ex_bug"
)
m1 = load_module(PROJECT_DIR / "m1_task_graph.py", "b01_c17_m1")
m2 = load_module(PROJECT_DIR / "m2_kahn_sort.py", "b01_c17_m2")
sched_mod = load_module(PROJECT_DIR / "scheduler.py", "b01_c17_scheduler")


def test_tree_traversals_pre_post_and_bfs() -> None:
    root = ex_tree.TreeNode("A")
    b = root.add_child(ex_tree.TreeNode("B"))
    b.add_child(ex_tree.TreeNode("D"))
    b.add_child(ex_tree.TreeNode("E"))
    root.add_child(ex_tree.TreeNode("C"))

    assert ex_tree.preorder_dfs(root) == ["A", "B", "D", "E", "C"]
    assert ex_tree.postorder_dfs(root) == ["D", "E", "B", "C", "A"]
    assert ex_tree.level_order_bfs(root) == ["A", "B", "C", "D", "E"]


def test_priority_heap_tie_breaks_deterministically() -> None:
    pq = ex_heap.PriorityDispatchQueue()
    pq.push(ex_heap.DispatchJob("J-20", "Low", priority=3))
    pq.push(ex_heap.DispatchJob("J-02", "High B", priority=1))
    pq.push(ex_heap.DispatchJob("J-01", "High A", priority=1))
    pq.push(ex_heap.DispatchJob("J-10", "Med", priority=2))

    order = [pq.pop().job_id for _ in range(len(pq))]
    assert order == ["J-01", "J-02", "J-10", "J-20"]

    with pytest.raises(IndexError):
        pq.pop()


def test_graph_bfs_dfs_and_cycle_detection() -> None:
    dag = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
    assert ex_graph.bfs_order(dag, "A") == ["A", "B", "C", "D"]
    assert ex_graph.dfs_order(dag, "A") == ["A", "B", "D", "C"]
    assert ex_graph.has_cycle(dag) is False

    cyclic = {"A": ["B"], "B": ["C"], "C": ["B"]}
    assert ex_graph.has_cycle(cyclic) is True


def test_scheduler_respects_dependencies_and_priority_order() -> None:
    scheduler = sched_mod.TaskScheduler()
    scheduler.add_task(
        sched_mod.ScheduledTask("T-01", "Checkout", priority=2)
    )
    scheduler.add_task(
        sched_mod.ScheduledTask("T-02", "Plumbing", priority=1)
    )
    scheduler.add_task(sched_mod.ScheduledTask("T-03", "Linens", priority=2))
    scheduler.add_task(sched_mod.ScheduledTask("T-04", "Minibar", priority=3))
    scheduler.add_task(sched_mod.ScheduledTask("T-05", "Inspect", priority=1))

    scheduler.add_dependency("T-03", depends_on="T-01")
    scheduler.add_dependency("T-04", depends_on="T-01")
    scheduler.add_dependency("T-05", depends_on="T-02")
    scheduler.add_dependency("T-05", depends_on="T-03")
    scheduler.add_dependency("T-05", depends_on="T-04")

    plan_ids = [task.task_id for task in scheduler.schedule()]
    # T-02 (P1) beats T-01 (P2) initially; then T-01 unlocks T-03 (P2) and
    # T-04 (P3); finally T-05 (P1) runs once all prerequisites complete.
    assert plan_ids == ["T-02", "T-01", "T-03", "T-04", "T-05"]


def test_scheduler_deterministic_tie_breaking_same_priority() -> None:
    scheduler = sched_mod.TaskScheduler()
    # Register out of lexical order with identical priorities
    for tid in ("T-09", "T-02", "T-05", "T-01"):
        scheduler.add_task(
            sched_mod.ScheduledTask(tid, f"Task {tid}", priority=2)
        )

    plan_ids = [task.task_id for task in scheduler.schedule()]
    assert plan_ids == ["T-01", "T-02", "T-05", "T-09"]


def test_scheduler_duplicate_edge_is_idempotent() -> None:
    scheduler = sched_mod.TaskScheduler()
    scheduler.add_task(sched_mod.ScheduledTask("A", "First", priority=2))
    scheduler.add_task(sched_mod.ScheduledTask("B", "Second", priority=1))
    scheduler.add_dependency("B", depends_on="A")
    scheduler.add_dependency("B", depends_on="A")  # Duplicate edge!

    assert [t.task_id for t in scheduler.schedule()] == ["A", "B"]


def test_scheduler_detects_direct_and_multi_node_cycles() -> None:
    # Self-cycle: A depends on A
    self_loop = sched_mod.TaskScheduler()
    self_loop.add_task(sched_mod.ScheduledTask("A", "Self", priority=1))
    self_loop.add_dependency("A", depends_on="A")
    with pytest.raises(sched_mod.CycleError) as exc_info:
        self_loop.schedule()
    assert exc_info.value.blocked_task_ids == ("A",)

    # 3-node cycle with an unblocked entry node X
    ring = sched_mod.TaskScheduler()
    for tid in ("X", "A", "B", "C"):
        ring.add_task(sched_mod.ScheduledTask(tid, f"Node {tid}", priority=1))
    ring.add_dependency("A", depends_on="X")
    ring.add_dependency("B", depends_on="A")
    ring.add_dependency("C", depends_on="B")
    ring.add_dependency("A", depends_on="C")

    with pytest.raises(sched_mod.CycleError) as ring_exc:
        ring.schedule()
    assert ring_exc.value.blocked_task_ids == ("A", "B", "C")


def test_scheduler_validation_errors() -> None:
    scheduler = sched_mod.TaskScheduler()
    scheduler.add_task(sched_mod.ScheduledTask("T-01", "Task 1", priority=1))

    with pytest.raises(sched_mod.DuplicateTaskError):
        scheduler.add_task(sched_mod.ScheduledTask("T-01", "Dup", priority=1))

    with pytest.raises(sched_mod.TaskNotFoundError):
        scheduler.add_dependency("T-99", depends_on="T-01")

    with pytest.raises(sched_mod.TaskNotFoundError):
        scheduler.add_dependency("T-01", depends_on="T-99")

    with pytest.raises(ValueError):
        sched_mod.ScheduledTask("", "Blank ID", priority=1)
    with pytest.raises(ValueError):
        sched_mod.ScheduledTask("T-02", "Zero priority", priority=0)


def test_milestones_and_render_plan() -> None:
    g = m1.TaskGraph()
    g.add_task(m1.ScheduledTask("A", "Alpha", priority=1))
    g.add_task(m1.ScheduledTask("B", "Beta", priority=2))
    g.add_dependency("B", depends_on="A")
    assert g.ready_task_ids() == ["A"]

    s2 = m2.BasicTaskScheduler()
    s2.add_task(m2.ScheduledTask("A", "Alpha", priority=1))
    s2.add_task(m2.ScheduledTask("B", "Beta", priority=2))
    s2.add_dependency("B", depends_on="A")
    assert [t.task_id for t in s2.execution_order()] == ["A", "B"]

    full = sched_mod.TaskScheduler()
    full.add_task(sched_mod.ScheduledTask("T-01", "Check", priority=1))
    rendered = full.render_plan()
    assert "PRIORITY-AWARE EXECUTION PLAN" in rendered
    assert "T-01" in rendered


def test_debugging_lab_heap_tiebreaker_raises_type_error() -> None:
    with pytest.raises(TypeError, match="'<' not supported"):
        ex_bug.trigger_bug()
