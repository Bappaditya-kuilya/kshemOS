"""Regression #1401: geofence boundaries/rules/alerts require verified roles."""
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


BOUNDARY = {
    "id": "BND-1401",
    "name": "Test Boundary",
    "center_lat": 28.61,
    "center_lng": 77.20,
    "radius_km": 5.0,
    "zone_type": "hotspot",
}


def test_anonymous_cannot_list_create_or_delete():
    client = TestClient(app)
    assert client.get("/api/geofence/boundaries").status_code == 401
    assert client.post("/api/geofence/boundaries", json=BOUNDARY).status_code == 401
    assert client.delete("/api/geofence/boundaries/ANY").status_code == 401
    assert client.get("/api/geofence/alerts").status_code == 401


def test_officer_can_create_but_not_delete():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    r = client.post("/api/geofence/boundaries", json=BOUNDARY)
    assert r.status_code == 201
    bid = r.json().get("id") or r.json().get("boundary_id") or "BND-1401"
    assert client.delete(f"/api/geofence/boundaries/{bid}").status_code == 403


def test_supervisor_can_delete():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="supervisor", subject="SUP-1", officer_id="SUP-1"
    )
    client = TestClient(app)
    r = client.post("/api/geofence/boundaries", json={**BOUNDARY, "id": "BND-1401-SUP"})
    bid = r.json().get("id") or "BND-1401-SUP"
    assert client.delete(f"/api/geofence/boundaries/{bid}").status_code in (200, 204)
