"""In-memory outbox bridge for incident events with TTL/size eviction (see #1484).

The outbox is a size-capped deque of (timestamp, event) entries. Expired
entries are pruned on write and on read, so the in-memory outbox cannot grow
without bound.
"""

from __future__ import annotations

from collections import deque
from threading import Lock
from time import time
from typing import Any

# Maximum number of outbox events retained in memory.
MAX_OUTBOX_EVENTS = 1000
# Maximum age (seconds) of an outbox event before it is considered expired.
OUTBOX_TTL_SECONDS = 3600

_outbox_events: deque = deque(maxlen=MAX_OUTBOX_EVENTS)
_lock = Lock()


def _now() -> float:
    return time()


def _prune_expired_locked(max_age_seconds: float) -> int:
    """Remove expired entries from the front of the deque. Caller holds _lock."""
    cutoff = _now() - max_age_seconds
    removed = 0
    while _outbox_events and _outbox_events[0][0] < cutoff:
        _outbox_events.popleft()
        removed += 1
    return removed


def prune_expired(max_age_seconds: float | None = None) -> int:
    """Prune outbox events older than max_age_seconds (default OUTBOX_TTL_SECONDS).

    Returns the number of entries removed.
    """
    if max_age_seconds is None:
        max_age_seconds = OUTBOX_TTL_SECONDS
    with _lock:
        return _prune_expired_locked(max_age_seconds)


def append_event(event: dict[str, Any]) -> None:
    """Append an event to the outbox.

    The deque's maxlen caps the total count (oldest evicted automatically), and
    expired entries are pruned on every write.
    """
    entry = (_now(), event)
    with _lock:
        _outbox_events.append(entry)
        _prune_expired_locked(OUTBOX_TTL_SECONDS)


def list_outbox_events() -> list[dict[str, Any]]:
    """Return the current outbox events (expired pruned, size-capped)."""
    with _lock:
        _prune_expired_locked(OUTBOX_TTL_SECONDS)
        return [event for _, event in _outbox_events]


def outbox_size() -> int:
    """Return the current number of events in the outbox."""
    with _lock:
        return len(_outbox_events)


def reset_bridge_state() -> None:
    """Clear the in-memory outbox. Intended for tests only."""
    with _lock:
        _outbox_events.clear()
