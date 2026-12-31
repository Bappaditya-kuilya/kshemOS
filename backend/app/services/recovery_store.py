"""In-memory recovery store for journeys with TTL/size eviction (see #1485).

Journeys are timestamped on write. Expired entries are pruned on write and on
read, and the dict is size-capped by evicting the oldest entry, so
_MEMORY_JOURNEYS cannot grow without bound.
"""

from __future__ import annotations

from threading import Lock
from time import time
from typing import Any

# Maximum number of journeys retained in memory.
MAX_MEMORY_JOURNEYS = 1000
# Maximum age (seconds) of a journey before it is considered expired.
JOURNEY_TTL_SECONDS = 3600

_MEMORY_JOURNEYS: dict[str, dict[str, Any]] = {}
_MEMORY_LOCK = Lock()


def _now() -> float:
    return time()


def _prune_expired_locked(max_age_seconds: float) -> int:
    """Remove expired entries, then evict oldest if over cap. Caller holds lock."""
    cutoff = _now() - max_age_seconds
    removed = 0
    expired = [
        jid
        for jid, journey in _MEMORY_JOURNEYS.items()
        if journey.get("_ts", 0) < cutoff
    ]
    for jid in expired:
        del _MEMORY_JOURNEYS[jid]
        removed += 1
    while len(_MEMORY_JOURNEYS) > MAX_MEMORY_JOURNEYS:
        oldest = next(iter(_MEMORY_JOURNEYS))
        del _MEMORY_JOURNEYS[oldest]
        removed += 1
    return removed


def prune_expired(max_age_seconds: float | None = None) -> int:
    """Prune expired journeys and enforce the size cap.

    Returns the number of entries removed.
    """
    if max_age_seconds is None:
        max_age_seconds = JOURNEY_TTL_SECONDS
    with _MEMORY_LOCK:
        return _prune_expired_locked(max_age_seconds)


def save_journey(journey_id: str, journey: dict[str, Any]) -> None:
    """Persist a journey in memory, timestamped, then prune/evict."""
    entry = dict(journey)
    entry["_id"] = journey_id
    entry["_ts"] = _now()
    with _MEMORY_LOCK:
        _MEMORY_JOURNEYS[journey_id] = entry
        _prune_expired_locked(JOURNEY_TTL_SECONDS)


def get_journey(journey_id: str) -> dict[str, Any] | None:
    """Return a journey by id (prunes expired first)."""
    with _MEMORY_LOCK:
        _prune_expired_locked(JOURNEY_TTL_SECONDS)
        entry = _MEMORY_JOURNEYS.get(journey_id)
        return dict(entry) if entry else None


def list_journeys() -> list[dict[str, Any]]:
    """Return all current journeys (prunes expired first)."""
    with _MEMORY_LOCK:
        _prune_expired_locked(JOURNEY_TTL_SECONDS)
        return [dict(journey) for journey in _MEMORY_JOURNEYS.values()]


def reset_store() -> None:
    """Clear the in-memory journey store. Intended for tests only."""
    with _MEMORY_LOCK:
        _MEMORY_JOURNEYS.clear()
