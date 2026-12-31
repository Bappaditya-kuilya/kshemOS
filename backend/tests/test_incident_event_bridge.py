"""
Unit tests for incident_event_bridge outbox TTL/size eviction (see #1484).

Verifies the in-memory outbox cannot grow without bound: it is size-capped via
deque(maxlen=...) and entries are pruned by TTL on write and on read.
"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services import incident_event_bridge as ieb


def _event(i: int) -> dict:
    return {"type": "incident", "payload": {"i": i}}


def test_outbox_cannot_grow_beyond_bound():
    """Appending far more than MAX_OUTBOX_EVENTS must stay capped."""
    ieb.reset_bridge_state()
    n = ieb.MAX_OUTBOX_EVENTS + 5000
    for i in range(n):
        ieb.append_event(_event(i))
    assert ieb.outbox_size() <= ieb.MAX_OUTBOX_EVENTS
    assert len(ieb.list_outbox_events()) <= ieb.MAX_OUTBOX_EVENTS


def test_prune_expired_removes_stale_events():
    """Events older than max_age_seconds are removed by prune_expired."""
    ieb.reset_bridge_state()
    ieb.append_event(_event(1))
    assert ieb.outbox_size() == 1
    # Prune with a tiny max_age so the just-added event is expired.
    removed = ieb.prune_expired(max_age_seconds=0)
    assert removed == 1
    assert ieb.outbox_size() == 0


def test_list_prunes_expired_on_read():
    """Reading the outbox prunes expired entries."""
    ieb.reset_bridge_state()
    ieb.append_event(_event(1))
    ieb.prune_expired(max_age_seconds=0)
    assert ieb.list_outbox_events() == []


def test_reset_bridge_state_clears_outbox():
    """reset_bridge_state empties the outbox (intended for tests)."""
    ieb.reset_bridge_state()
    ieb.append_event(_event(1))
    assert ieb.outbox_size() == 1
    ieb.reset_bridge_state()
    assert ieb.outbox_size() == 0


def test_outbox_evicts_oldest_when_full():
    """When the deque cap is reached, oldest events are evicted."""
    ieb.reset_bridge_state()
    cap = ieb.MAX_OUTBOX_EVENTS
    for i in range(cap + 100):
        ieb.append_event(_event(i))
    events = ieb.list_outbox_events()
    assert len(events) == cap
    # Oldest evicted: first retained payload should be the (cap+100 - cap)th.
    assert events[0]["payload"]["i"] == 100
