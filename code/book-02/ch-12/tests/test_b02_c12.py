"""Pytest verification suite for Book 2, Chapter 12."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH12_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH12_DIR / "project"
EXAMPLES_DIR = CH12_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


cr = load_module(PROJECT_DIR / "campus_router.py", "b02_c12_campus_router")
m1 = load_module(PROJECT_DIR / "m1_weighted_graph.py", "b02_c12_m1")
m2 = load_module(PROJECT_DIR / "m2_legacy_adapter.py", "b02_c12_m2")
m3 = load_module(PROJECT_DIR / "m3_dijkstra_and_prim.py", "b02_c12_m3")
ex_ad = load_module(
    EXAMPLES_DIR / "adapter_legacy_feed.py", "b02_c12_ex_adapter"
)
ex_dij = load_module(EXAMPLES_DIR / "dijkstra_trace.py", "b02_c12_ex_dij")
ex_prim = load_module(EXAMPLES_DIR / "prim_mst_trace.py", "b02_c12_ex_prim")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "negative_weight_dijkstra_bug.py",
    "b02_c12_ex_bug",
)


def test_weighted_graph_rejects_negative_weights_and_blank_nodes() -> None:
    g = cr.WeightedGraph()
    with pytest.raises(ValueError, match="non-negative"):
        g.add_edge("A", "B", -10)
    with pytest.raises(ValueError, match="blank"):
        g.add_edge(" ", "B", 5)


def test_facade_dijkstra_finds_multi_hop_shorter_path() -> None:
    router = cr.CampusRouterFacade(
        cr.LegacyCsvMapAdapter(cr.SAMPLE_CAMPUS_CSV)
    )
    # GATE -> CAFE (70) -> LIB (40) -> DORM (110) = 220m
    # Beats GATE -> CAFE (70) -> DORM (160) = 230m
    # Beats GATE -> LIB (120) -> DORM (110) = 230m
    plan = router.best_route("GATE", "DORM")
    assert plan.total_distance == 220
    assert plan.path == ("GATE", "CAFE", "LIB", "DORM")

    same = router.best_route("LIB", "LIB")
    assert same.total_distance == 0
    assert same.path == ("LIB",)


def test_facade_prim_mst_connects_all_buildings_at_minimum_cost() -> None:
    router = cr.CampusRouterFacade(
        cr.LegacyCsvMapAdapter(cr.SAMPLE_CAMPUS_CSV)
    )
    mst = router.cable_backbone("GATE")
    # 5 buildings => V - 1 = 4 edges:
    # GATE-CAFE(70), CAFE-LIB(40), LIB-LAB(90), LAB-DORM(50) => 250m
    assert len(mst.edges) == len(router.buildings()) - 1
    assert mst.total_cost == 250


def test_unreachable_node_and_disconnected_mst_raise_value_error() -> None:
    g = cr.WeightedGraph()
    g.add_edge("A", "B", 10)
    g.add_node("ISLAND")

    with pytest.raises(ValueError, match="No route exists"):
        cr.dijkstra_shortest_path(g, "A", "ISLAND")
    with pytest.raises(ValueError, match="disconnected"):
        cr.prim_minimum_spanning_tree(g, "A")
    with pytest.raises(KeyError, match="Unknown goal node"):
        cr.dijkstra_shortest_path(g, "A", "GHOST")


def test_examples_and_milestones() -> None:
    adapter = ex_ad.LegacyWalkwayAdapter(ex_ad.LegacyWalkwayFeed())
    assert ex_ad.summarize_edges(adapter) == 290

    d_cost, d_path = ex_dij.dijkstra(
        {"A": [("B", 4), ("C", 1)], "C": [("B", 2)], "B": []}, "A", "B"
    )
    assert (d_cost, d_path) == (3, ["A", "C", "B"])

    p_cost, p_edges = ex_prim.prim_mst(
        {
            "A": [("B", 4), ("C", 1)],
            "B": [("A", 4), ("C", 2)],
            "C": [("A", 1), ("B", 2)],
        },
        "A",
    )
    assert p_cost == 3
    assert len(p_edges) == 2

    g1 = m1.WeightedGraph()
    g1.add_edge("X", "Y", 5)
    assert g1.nodes() == ("X", "Y")
    assert len(m2.LegacyCsvMapAdapter(cr.SAMPLE_CAMPUS_CSV).load_edges()) == 7
    g3 = m3.WeightedGraph()
    g3.add_edge("X", "Y", 5)
    assert m3.dijkstra_shortest_path(g3, "X", "Y").total_distance == 5


def test_debugging_lab_negative_weight_silently_breaks_dijkstra() -> None:
    with pytest.raises(
        AssertionError, match="Negative weight broke Dijkstra"
    ):
        ex_bug.trigger_bug()
