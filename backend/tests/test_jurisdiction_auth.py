"""Regression #1402: jurisdiction router requires verified officers on all routes."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.security import Principal, get_current_principal


@pytest.fixture(autouse=True)
def _clean_overrides():
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


def test_anonymous_cannot_read_or_mutate_jurisdictions():
    client = TestClient(app)
    assert client.get("/api/jurisdiction/jurisdictions").status_code == 401
    assert client.post("/api/jurisdiction/jurisdictions", json={}).status_code == 401
    assert client.get("/api/jurisdiction/service-areas").status_code == 401
    assert client.post("/api/jurisdiction/snapshots/ANY/restore", json={}).status_code == 401


def test_officer_can_list_and_create():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    assert client.get("/api/jurisdiction/jurisdictions").status_code == 200
    r = client.post("/api/jurisdiction/jurisdictions", json={"name": "Test Jurisdiction"})
    assert r.status_code == 200


def test_officer_cannot_review_proposal_but_supervisor_can():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    body = {"reviewer_code": "FORGED", "decision": "approved", "reviewer_notes": "ok"}
    assert client.post("/api/jurisdiction/proposals/ANY/review", json=body).status_code == 403

    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="supervisor", subject="SUP-VERIFIED", officer_id="SUP-VERIFIED"
    )
    # Passes role gate (404 on unknown proposal, not 401/403).
    assert client.post("/api/jurisdiction/proposals/ANY/review", json=body).status_code == 404
