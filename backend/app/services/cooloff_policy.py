"""
Cool-off policy in-memory session store for guardian verification flows.

Holds short-lived cool-off sessions created when a citizen or officer requests
guardian verification during a cool-off period. The store is bounded so it
cannot grow without bound:

* Sessions carry ``created_at`` / ``created_at_ms`` timestamps.
* :func:`prune_expired` drops sessions older than a retention window (TTL).
* A hard size cap evicts the oldest sessions first (LRU by creation time).

Both limits are enforced on every insert, so long-running processes never leak
memory through forgotten cool-off sessions.
"""

from __future__ import annotations

import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

_lock = threading.RLock()

# In-memory store of cool-off sessions, keyed by session_id.
_COOLOFF_SESSIONS: dict[str, dict[str, Any]] = {}

# Retention window: sessions older than this are considered expired (default 24h).
COOLOFF_SESSION_TTL_SECONDS = 24 * 60 * 60
# Hard cap on total sessions; the oldest are evicted first when at capacity.
MAX_COOLOFF_SESSIONS = 10_000


def _now_ms() -> int:
    return int(time.time() * 1000)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def prune_expired(ttl_seconds: int = COOLOFF_SESSION_TTL_SECONDS) -> int:
    """Remove sessions older than ``ttl_seconds`` based on ``created_at_ms``.

    Returns the number of sessions removed.
    """
    now = _now_ms()
    cutoff_ms = now - ttl_seconds * 1000
    removed = 0
    with _lock:
        stale = [
            session_id
            for session_id, record in _COOLOFF_SESSIONS.items()
            if record.get("created_at_ms", 0) < cutoff_ms
        ]
        for session_id in stale:
            _COOLOFF_SESSIONS.pop(session_id, None)
            removed += 1
    return removed


def request_guardian_verification(
    citizen_id: str,
    guardian_id: str,
    reason: str = "cool_off_verification",
    ttl_seconds: Optional[int] = None,
) -> dict[str, Any]:
    """Create a cool-off session for guardian verification.

    Expired sessions are pruned before the insert and the size cap is enforced,
    evicting the oldest sessions when the store is full.
    """
    effective_ttl = ttl_seconds or COOLOFF_SESSION_TTL_SECONDS
    with _lock:
        prune_expired(effective_ttl)
        # Make room for the new session: evict oldest while at/over cap so the
        # store never exceeds MAX_COOLOFF_SESSIONS after the insert.
        while len(_COOLOFF_SESSIONS) >= MAX_COOLOFF_SESSIONS:
            oldest_id = min(
                _COOLOFF_SESSIONS.items(),
                key=lambda kv: kv[1].get("created_at_ms", 0),
            )[0]
            _COOLOFF_SESSIONS.pop(oldest_id, None)

        session_id = f"CLF-{uuid.uuid4().hex[:6].upper()}"
        now = _now_ms()
        session_record = {
            "session_id": session_id,
            "citizen_id": citizen_id,
            "guardian_id": guardian_id,
            "reason": reason,
            "status": "PENDING",
            "created_at": _now_iso(),
            "created_at_ms": now,
            "expires_at_ms": now + effective_ttl * 1000,
            "outcome": None,
            "outcome_at": None,
            "outcome_at_ms": None,
            "verified_by": None,
        }
        _COOLOFF_SESSIONS[session_id] = session_record
        return dict(session_record)


def record_cooloff_outcome(
    session_id: str,
    outcome: str,
    verified_by: Optional[str] = None,
) -> dict[str, Any]:
    """Record the outcome of a cool-off guardian verification session.

    Mutates the existing session in place (status, outcome, timestamps).
    Raises KeyError when the session is unknown or already pruned.
    """
    with _lock:
        if session_id not in _COOLOFF_SESSIONS:
            raise KeyError(f"Cool-off session not found: {session_id}")

        record = _COOLOFF_SESSIONS[session_id]
        now = _now_ms()
        record["status"] = "COMPLETED"
        record["outcome"] = outcome
        record["outcome_at"] = _now_iso()
        record["outcome_at_ms"] = now
        record["verified_by"] = verified_by
        return dict(record)


def get_cooloff_session(session_id: str) -> Optional[dict[str, Any]]:
    """Retrieve a cool-off session by id without mutating the store."""
    with _lock:
        record = _COOLOFF_SESSIONS.get(session_id)
        return dict(record) if record else None


def list_cooloff_sessions(
    status: Optional[str] = None, limit: int = 100
) -> list[dict[str, Any]]:
    """List cool-off sessions, optionally filtered by status, capped at ``limit``."""
    with _lock:
        results: list[dict[str, Any]] = []
        for record in _COOLOFF_SESSIONS.values():
            if status is not None and record.get("status") != status:
                continue
            results.append(dict(record))
            if len(results) >= limit:
                break
        return results


def reset_cooloff_store() -> None:
    """Reset the cool-off sessions store (test-only helper)."""
    with _lock:
        global _COOLOFF_SESSIONS
        _COOLOFF_SESSIONS = {}
