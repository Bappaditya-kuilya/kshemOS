"""
Path-enumeration bounding tests for the money-trail freeze impact (Issue #1482).

Verifies that all_simple_paths enumeration is replaced by a capped
shortest_simple_paths enumeration so an oversized / highly-connected graph
cannot cause exponential DoS via the /api/trail endpoint.
"""
import os
import sys

import networkx as nx
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services import trail_tracer
from app.services.trail_tracer import MAX_NODES, MAX_PATHS


def _layered_graph(width: int, layers: int) -> nx.DiGraph:
    """DAG with ``width ** layers`` simple paths from SRC to DST."""
    graph = nx.DiGraph()
    src, dst = "SRC", "DST"
    graph.add_node(src)
    graph.add_node(dst)

    previous = [src]
    for layer in range(layers):
        current = [f"L{layer}-{i}" for i in range(width)]
        for node in current:
            graph.add_node(node)
        for u in previous:
            for v in current:
                graph.add_edge(
                    u,
                    v,
                    tx_id=f"TX-{u}-{v}",
                    amount=100.0,
                    latency_seconds=10,
                    channel="UPI",
                    weight=10,
                )
        previous = current

    for u in previous:
        graph.add_edge(
            u,
            dst,
            tx_id=f"TX-{u}-{dst}",
            amount=100.0,
            latency_seconds=10,
            channel="UPI",
            weight=10,
        )
    return graph


def test_path_enumeration_is_capped(monkeypatch):
    """A graph with many simple paths must return a capped path_count."""

    # width=4, layers=3 => 4**3 = 64 potential simple paths > MAX_PATHS (50).
    graph = _layered_graph(width=4, layers=3)
    monkeypatch.setattr(trail_tracer, "build_transaction_graph", lambda: graph)

    result = trail_tracer.trace_money_trail("SRC", "DST")

    assert result["source_account"] == "SRC"
    assert result["target_account"] == "DST"
    assert result["path_count"] >= 1
    # Enumeration must be bounded regardless of how many simple paths exist.
    assert result["path_count"] <= MAX_PATHS


def test_oversized_graph_is_rejected(monkeypatch):
    """A graph larger than MAX_NODES must be rejected instead of enumerated."""

    def fake_build() -> nx.DiGraph:
        graph = nx.DiGraph()
        graph.add_node("SRC")
        graph.add_node("DST")
        graph.add_edge(
            "SRC",
            "DST",
            tx_id="TX-1",
            amount=100.0,
            latency_seconds=10,
            channel="UPI",
            weight=10,
        )
        for i in range(MAX_NODES + 1):
            graph.add_node(f"FILLER-{i}")
        return graph

    monkeypatch.setattr(trail_tracer, "build_transaction_graph", fake_build)

    with pytest.raises(ValueError, match="Graph too large"):
        trail_tracer.trace_money_trail("SRC", "DST")
