"""
Concurrency tests for fraud graph mutation locking (Issue #1481).

Verifies that concurrent injections of harvested mule accounts into the shared
fraud graph do not corrupt the module-global NetworkX graph or the account sets.
"""
import os
import sys
import threading

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services import fraud_graph

TEST_PREFIX = "CONC-"


def _reset_conc_state():
    """Best-effort cleanup of the synthetic accounts this test injects."""
    with fraud_graph._graph_lock:
        fraud_graph._graph = None
        for account in list(fraud_graph.HARVESTED_HONEYPOT_ACCOUNTS):
            if account.startswith(TEST_PREFIX):
                fraud_graph.HARVESTED_HONEYPOT_ACCOUNTS.discard(account)
        for account in list(fraud_graph.FLAGGED_ACCOUNTS):
            if account.startswith(TEST_PREFIX):
                fraud_graph.FLAGGED_ACCOUNTS.discard(account)
        for account in list(fraud_graph.KNOWN_MULE_ACCOUNTS):
            if account.startswith(TEST_PREFIX):
                fraud_graph.KNOWN_MULE_ACCOUNTS.discard(account)


def test_concurrent_mule_injection_is_lock_guarded():
    """Two threads injecting mule accounts concurrently must not corrupt the graph."""

    _reset_conc_state()

    n_per_thread = 40
    errors = []

    def worker(letter: str) -> None:
        try:
            for i in range(n_per_thread):
                account = f"{TEST_PREFIX}{letter}{i:03d}"
                fraud_graph.inject_harvested_mule_account(
                    account, connected_to="ACC-1002"
                )
        except Exception as exc:  # pragma: no cover - defensive
            errors.append(exc)

    # Also hammer a single hot account from two threads at once (race on add_node/edge).
    hot_account = f"{TEST_PREFIX}HOT000"
    errors_hot = []

    def hot_worker() -> None:
        try:
            for _ in range(20):
                fraud_graph.inject_harvested_mule_account(
                    hot_account, connected_to="ACC-1002"
                )
        except Exception as exc:  # pragma: no cover - defensive
            errors_hot.append(exc)

    t1 = threading.Thread(target=worker, args=("A",))
    t2 = threading.Thread(target=worker, args=("B",))
    t3 = threading.Thread(target=hot_worker)
    t4 = threading.Thread(target=hot_worker)

    t1.start()
    t2.start()
    t3.start()
    t4.start()
    t1.join()
    t2.join()
    t3.join()
    t4.join()

    assert not errors, f"errors during concurrent injection: {errors}"
    assert not errors_hot, f"errors during hot-account injection: {errors_hot}"

    graph = fraud_graph.get_graph_snapshot()
    expected = {
        f"{TEST_PREFIX}{letter}{i:03d}"
        for letter in "AB"
        for i in range(n_per_thread)
    }
    expected.add(hot_account)

    # Every injected account must be present in the graph and all three account sets.
    for account in expected:
        assert account in graph, f"missing node {account}"
        assert account in fraud_graph.HARVESTED_HONEYPOT_ACCOUNTS
        assert account in fraud_graph.FLAGGED_ACCOUNTS
        assert account in fraud_graph.KNOWN_MULE_ACCOUNTS

    # The graph must remain a valid, readable snapshot (no corruption).
    assert graph.number_of_nodes() >= len(expected)
    ring = fraud_graph.get_ring_info(hot_account)
    assert ring["is_flagged"] is True
    assert ring["harvested_by_honeypot"] is True

    _reset_conc_state()
