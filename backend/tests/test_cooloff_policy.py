"""
Unit tests for the cool-off policy in-memory session store.

Validates:
1. Session creation carries a CLF- id, citizen/guardian ids, and created_at.
2. record_cooloff_outcome mutates the session in place (no duplicates).
3. prune_expired removes sessions older than the TTL while keeping recent ones.
4. The session store is size-capped; oldest sessions are evicted first.
5. Existing cool-off scoring/guardian flow surface area (get/list/reset) works.
"""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from app.services import cooloff_policy


@pytest.fixture(autouse=True)
def reset_cooloff_store():
    cooloff_policy.reset_cooloff_store()
    yield
    cooloff_policy.reset_cooloff_store()


def test_session_creation_carries_clf_id_and_timestamps():
    session = cooloff_policy.request_guardian_verification(
        citizen_id="CIT-1", guardian_id="GRD-1001", reason="suspicious_call"
    )
    assert session["session_id"].startswith("CLF-")
    assert session["session_id"][4:].isalnum()
    assert len(session["session_id"]) == len("CLF-") + 6
    assert session["citizen_id"] == "CIT-1"
    assert session["guardian_id"] == "GRD-1001"
    assert session["reason"] == "suspicious_call"
    assert session["status"] == "PENDING"
    assert session["outcome"] is None
    assert "created_at" in session
    assert "created_at_ms" in session
    assert session["expires_at_ms"] > session["created_at_ms"]


def test_record_cooloff_outcome_mutates_session_in_place():
    session = cooloff_policy.request_guardian_verification("CIT-1", "GRD-1001")

    updated = cooloff_policy.record_cooloff_outcome(
        session["session_id"], "VERIFIED", verified_by="OFF-DELHI-101"
    )

    assert updated["status"] == "COMPLETED"
    assert updated["outcome"] == "VERIFIED"
    assert updated["verified_by"] == "OFF-DELHI-101"
    assert updated["outcome_at_ms"] is not None
    assert updated["outcome_at_ms"] >= session["created_at_ms"]
    # Same underlying record: no duplicate session created.
    stored = cooloff_policy.get_cooloff_session(session["session_id"])
    assert stored is not None
    assert stored["outcome"] == "VERIFIED"
    assert stored["status"] == "COMPLETED"


def test_record_cooloff_outcome_unknown_session_raises_key_error():
    with pytest.raises(KeyError):
        cooloff_policy.record_cooloff_outcome("CLF-NONEXISTENT", "VERIFIED")


def test_prune_expired_removes_stale_sessions():
    recent = cooloff_policy.request_guardian_verification("CIT-1", "GRD-1001")
    stale = cooloff_policy.request_guardian_verification("CIT-2", "GRD-1002")
    # Backdate the stale session beyond the retention window.
    cooloff_policy._COOLOFF_SESSIONS[stale["session_id"]]["created_at_ms"] = (
        int(time.time() * 1000) - 48 * 3600 * 1000
    )

    removed = cooloff_policy.prune_expired(ttl_seconds=24 * 60 * 60)

    assert removed == 1
    assert cooloff_policy.get_cooloff_session(recent["session_id"]) is not None
    assert cooloff_policy.get_cooloff_session(stale["session_id"]) is None


def test_prune_expired_keeps_recent_sessions():
    s1 = cooloff_policy.request_guardian_verification("CIT-1", "GRD-1001")
    s2 = cooloff_policy.request_guardian_verification("CIT-2", "GRD-1002")

    assert cooloff_policy.prune_expired(ttl_seconds=24 * 60 * 60) == 0
    assert cooloff_policy.get_cooloff_session(s1["session_id"]) is not None
    assert cooloff_policy.get_cooloff_session(s2["session_id"]) is not None


def test_session_store_is_size_capped_evicts_oldest():
    cooloff_policy.MAX_COOLOFF_SESSIONS = 3
    sessions = [
        cooloff_policy.request_guardian_verification(f"CIT-{i}", f"GRD-{i}")
        for i in range(6)
    ]

    assert len(cooloff_policy._COOLOFF_SESSIONS) == 3
    remaining_ids = {s["session_id"] for s in sessions[3:]}
    assert set(cooloff_policy._COOLOFF_SESSIONS.keys()) == remaining_ids
    for s in sessions[:3]:
        assert cooloff_policy.get_cooloff_session(s["session_id"]) is None


def test_list_cooloff_sessions_status_filter_and_limit():
    cooloff_policy.request_guardian_verification("CIT-1", "GRD-1001")
    cooloff_policy.request_guardian_verification("CIT-2", "GRD-1002")
    cooloff_policy.request_guardian_verification("CIT-3", "GRD-1003")

    first_id = next(iter(cooloff_policy._COOLOFF_SESSIONS))
    cooloff_policy.record_cooloff_outcome(first_id, "VERIFIED")

    pending = cooloff_policy.list_cooloff_sessions(status="PENDING")
    assert len(pending) == 2
    assert all(s["status"] == "PENDING" for s in pending)

    completed = cooloff_policy.list_cooloff_sessions(status="COMPLETED")
    assert len(completed) == 1

    limited = cooloff_policy.list_cooloff_sessions(limit=2)
    assert len(limited) == 2
