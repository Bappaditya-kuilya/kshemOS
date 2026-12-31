"""Regression #1406: field-seizure mutating endpoints require verified officers."""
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


RECORD = {
    "seizure_id": "FS-1406",
    "case_id": "INC-1406",
    "officer_badge": "OFF-1",
    "officer_name": "Test Officer",
    "police_station": "Central Cyber Crime Cell",
    "incident_id": "INC-1406",
    "device_category": "mobile",
    "make_model": "TestPhone X1",
    "imei1": "123456789012345",
    "seizure_bag_barcode": "BAG-1406",
}


def test_anonymous_cannot_mutate_seizures():
    client = TestClient(app)
    assert client.post("/api/field-seizure/records", json=RECORD).status_code == 401
    assert client.post("/api/field-seizure/sync", json={}).status_code == 401
    assert client.post("/api/field-seizure/verify-intake", json={}).status_code == 401
    assert client.post("/api/field-seizure/nfc/challenge", json={}).status_code == 401


def test_officer_passes_gates():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    assert client.post("/api/field-seizure/records", json=RECORD).status_code not in (401, 403)
    assert client.post("/api/field-seizure/sync", json={}).status_code not in (401, 403)
    assert client.post("/api/field-seizure/verify-intake", json={}).status_code not in (401, 403)
    assert client.post("/api/field-seizure/nfc/challenge", json={}).status_code not in (401, 403)
