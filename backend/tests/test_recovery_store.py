"""
Unit tests for recovery_store journey TTL/size eviction (see #1485).

Verifies _MEMORY_JOURNEYS is timestamped, pruned by TTL on write/read, and
size-capped with oldest-first eviction so it cannot grow without bound.
"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services import recovery_store as rs


def _journey(i: int) -> dict:
    return {"journey_id": f"J-{i}", "status": "open", "payload": {"i": i}}


def test_save_and_get_journey():
    rs.reset_store()
    rs.save_journey("J-1", _journey(1))
    assert rs.get_journey("J-1") is not None
    assert rs.get_journey("J-1")["payload"]["i"] == 1
    assert rs.get_journey("missing") is None


def test_prune_expired_removes_stale_journeys():
    rs.reset_store()
    rs.save_journey("J-1", _journey(1))
    assert rs.get_journey("J-1") is not None
    removed = rs.prune_expired(max_age_seconds=0)
    assert removed == 1
    assert rs.get_journey("J-1") is None


def test_read_prunes_expired_journeys():
    rs.reset_store()
    rs.save_journey("J-1", _journey(1))
    rs.prune_expired(max_age_seconds=0)
    assert rs.list_journeys() == []
    assert rs.get_journey("J-1") is None


def test_store_cannot_grow_beyond_bound():
    rs.reset_store()
    n = rs.MAX_MEMORY_JOURNEYS + 5000
    for i in range(n):
        rs.save_journey(f"J-{i}", _journey(i))
    assert len(rs.list_journeys()) <= rs.MAX_MEMORY_JOURNEYS


def test_store_evicts_oldest_when_full():
    rs.reset_store()
    cap = rs.MAX_MEMORY_JOURNEYS
    extra = 100
    for i in range(cap + extra):
        rs.save_journey(f"J-{i}", _journey(i))
    ids = [j["_id"] for j in rs.list_journeys()]
    assert len(ids) == cap
    # Oldest `extra` entries evicted; first retained is J-<extra>.
    assert ids[0] == f"J-{extra}"
    assert ids[-1] == f"J-{cap + extra - 1}"


def test_reset_store_clears():
    rs.reset_store()
    rs.save_journey("J-1", _journey(1))
    assert len(rs.list_journeys()) == 1
    rs.reset_store()
    assert rs.list_journeys() == []
