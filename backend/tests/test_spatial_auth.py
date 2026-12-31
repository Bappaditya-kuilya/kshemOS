"""Regression #1405: spatial-intelligence mutating endpoints require verified officers."""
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


INCIDENT = {
    "incident_type": "digital_arrest",
    "location_zone": "Central Zone",
    "latitude": 28.61,
    "longitude": 77.20,
    "severity": "high",
    "description": "test",
}


def test_anonymous_cannot_post_spatial():
    client = TestClient(app)
    assert client.post("/api/spatial/incidents", json=INCIDENT).status_code == 401
    assert client.post("/api/spatial/micro-advisory", json={}).status_code == 401
    assert client.post("/api/spatial/kde-patrol", json={}).status_code == 401


def test_officer_passes_spatial_gates():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    assert client.post("/api/spatial/incidents", json=INCIDENT).status_code not in (401, 403)
    assert client.post("/api/spatial/micro-advisory", json={}).status_code not in (401, 403)
    assert client.post("/api/spatial/kde-patrol", json={}).status_code not in (401, 403)
