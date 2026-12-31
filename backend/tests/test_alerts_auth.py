"""Regression #1397: alert dispatch/acknowledge and audit-log reads require verified roles."""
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


PAYLOAD = {
    "alert_id": "ALT-TEST-1397",
    "title": "Test alert",
    "severity": "high",
    "region": "Central Zone",
    "category": "fraud",
    "source": "test",
    "timestamp": 1,
}
# NOTE: dispatch handler body currently 500s on a pre-existing model-field
# mismatch (router expects incident_type/location_zone/etc.); gate tests
# assert authorization outcome, not handler success.


def test_anonymous_cannot_dispatch_acknowledge_or_read_audit():
    client = TestClient(app)
    assert client.post("/api/alerts/dispatch", json=PAYLOAD).status_code == 401
    assert client.post("/api/alerts/acknowledge", json={}).status_code == 401
    assert client.get("/api/alerts/audit-log").status_code == 401


def test_officer_can_dispatch_but_not_read_audit_log():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app, raise_server_exceptions=False)
    assert client.post("/api/alerts/dispatch", json=PAYLOAD).status_code not in (401, 403)
    assert client.get("/api/alerts/audit-log").status_code == 403


def test_supervisor_can_read_audit_log():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="supervisor", subject="SUP-1", officer_id="SUP-1"
    )
    client = TestClient(app)
    assert client.get("/api/alerts/audit-log").status_code == 200
