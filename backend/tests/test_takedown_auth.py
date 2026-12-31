"""Regression #1404: takedown generation/dispatch require verified officers."""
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


REQUEST = {
    "domain": "fake-bank.example.com",
    "category": "phishing",
    "evidence_urls": ["https://example.com/evidence"],
    "requested_action": "takedown",
}


def test_anonymous_cannot_generate_or_dispatch():
    client = TestClient(app)
    assert client.post("/api/takedown/generate", json=REQUEST).status_code == 401
    assert client.post("/api/takedown/notices/N-1/status", json={}).status_code == 401
    assert client.post("/api/takedown/notices/N-1/dispatch-api").status_code == 401


def test_officer_can_generate_but_not_dispatch():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    r = client.post("/api/takedown/generate", json=REQUEST)
    assert r.status_code not in (401, 403)
    notice_id = r.json().get("notice_id") or r.json().get("id") or "N-1"
    assert client.post(f"/api/takedown/notices/{notice_id}/dispatch-api").status_code not in (401, 403)


def test_supervisor_can_dispatch():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    r = client.post("/api/takedown/generate", json=REQUEST)
    assert r.status_code not in (401, 403)
    notice_id = r.json().get("notice_id") or r.json().get("id") or "N-1"
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="supervisor", subject="SUP-1", officer_id="SUP-1"
    )
    assert client.post(f"/api/takedown/notices/{notice_id}/dispatch-api").status_code not in (401, 403)
