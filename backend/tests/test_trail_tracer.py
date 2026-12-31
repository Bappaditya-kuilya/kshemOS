"""
Unit tests for trail_tracer path enumeration bounding (see #1483).

Verifies that all-simple-paths enumeration is capped at MAX_PATHS even on a
synthetic dense graph, so a large graph cannot trigger exponential / factorial
path enumeration (DoS).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import networkx as nx
import pytest

import app.services.trail_tracer as tt

MAX_PATHS = tt.MAX_PATHS


def _build_dense_graph() -> nx.DiGraph:
    """Directed layered graph with many simple paths from SRC to DST."""
    graph = nx.DiGraph()
    graph.add_node("SRC")
    graph.add_node("DST")
    layers = [[f"L{i}_{j}" for j in range(6)] for i in range(4)]
    prev = ["SRC"]
    for layer in layers:
        for u in prev:
            for v in layer:
                graph.add_edge(
                    u,
                    v,
                    tx_id=f"{u}->{v}",
                    amount=1000.0,
                    latency_seconds=10,
                    channel="IMPS",
                    weight=10,
                )
        prev = layer
    for u in prev:
        graph.add_edge(
            u,
            "DST",
            tx_id=f"{u}->DST",
            amount=1000.0,
            latency_seconds=10,
            channel="IMPS",
            weight=10,
        )
    return graph


def test_path_count_capped_on_dense_graph(monkeypatch):
    """Even a dense graph with many simple paths must not exceed MAX_PATHS."""
    monkeypatch.setattr(tt, "build_transaction_graph", lambda: _build_dense_graph())
    result = tt.trace_money_trail("SRC", "DST", max_hops=8)
    assert result["path_count"] <= MAX_PATHS
    assert len(result["paths"]) <= MAX_PATHS


def test_real_graph_still_returns_paths():
    """The pre-seeded graph still produces bounded, non-empty results."""
    result = tt.trace_money_trail("ACC-1001", "ACC-1010", max_hops=5)
    assert result["path_count"] >= 1
    assert result["path_count"] <= MAX_PATHS
    assert result["paths"][0]["is_fastest_chain"] is True


def test_path_count_never_exceeds_cap_no_target(monkeypatch):
    """No-target enumeration also stops after MAX_PATHS total."""
    monkeypatch.setattr(tt, "build_transaction_graph", lambda: _build_dense_graph())
    result = tt.trace_money_trail("SRC", max_hops=8)
    assert result["path_count"] <= MAX_PATHS
    assert len(result["paths"]) <= MAX_PATHS
