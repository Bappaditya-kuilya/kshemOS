"""Regression #1396: advisory create/authorize/dispatch require verified roles."""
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


def test_anonymous_cannot_create_authorize_or_dispatch():
    client = TestClient(app)
    assert client.post("/api/advisory/create", json={}).status_code == 401
    assert client.post("/api/advisory/ANY/authorize", json={}).status_code == 401
    assert client.post("/api/advisory/ANY/dispatch").status_code == 401


def test_officer_can_create_but_not_dispatch():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    r = client.post(
        "/api/advisory/create",
        json={
            "title": "Digital arrest scam warning",
            "description": "Police never ask for money on video call.",
            "severity": "critical",
        },
    )
    assert r.status_code in (200, 201)
    adv_id = r.json().get("advisory_id") or r.json().get("id")
    assert adv_id
    assert client.post(f"/api/advisory/{adv_id}/dispatch").status_code == 403


def test_supervisor_can_dispatch():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    r = client.post(
        "/api/advisory/create",
        json={
            "title": "Digital arrest scam warning",
            "description": "Police never ask for money on video call.",
            "severity": "critical",
        },
    )
    adv_id = r.json().get("advisory_id") or r.json().get("id")
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="supervisor", subject="SUP-1", officer_id="SUP-1"
    )
    # Supervisor passes the role gate; authorize then dispatch.
    auth = client.post(
        f"/api/advisory/{adv_id}/authorize",
        json={
            "authorizer_badge": "SUP-1",
            "authorizer_name": "Supervisor One",
            "authorizer_role": "supervisor",
            "decision": "approve",
        },
    )
    assert auth.status_code not in (401, 403)
    assert client.post(f"/api/advisory/{adv_id}/dispatch").status_code not in (401, 403)
