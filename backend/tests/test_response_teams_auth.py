"""Regression #1407: response-team reassign requires verified officer."""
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


REASSIGN = {"incident": "INC-1407", "reason": "Officer unavailable"}


def test_anonymous_cannot_reassign_team():
    client = TestClient(app)
    assert client.put("/api/officer/response-teams/1/reassign", json=REASSIGN).status_code == 401


def test_officer_cannot_reassign_team():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    assert client.put("/api/officer/response-teams/1/reassign", json=REASSIGN).status_code == 403


def test_supervisor_passes_reassign_gate():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="supervisor", subject="SUP-1", officer_id="SUP-1"
    )
    client = TestClient(app)
    # Team 1 exists (seeded). Gate passes; business logic may 200/400 depending on state,
    # but must not be 401/403.
    assert client.put("/api/officer/response-teams/1/reassign", json=REASSIGN).status_code not in (401, 403)
