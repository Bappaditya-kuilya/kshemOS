"""Regression #1403: scam model config/rollback/benchmark are admin-only."""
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


def test_anonymous_cannot_configure_rollback_or_benchmark():
    client = TestClient(app)
    assert client.post("/api/scam/models/config", json={}).status_code == 401
    assert client.post("/api/scam/models/rollback", json={}).status_code == 401
    assert client.post("/api/scam/benchmark", json={}).status_code == 401
    assert client.get("/api/scam/models").status_code == 401


def test_officer_cannot_tamper_models_but_admin_can():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    assert client.post("/api/scam/models/config", json={}).status_code == 403
    assert client.post("/api/scam/models/rollback", json={}).status_code == 403

    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="admin", subject="ADM-1", officer_id="ADM-1"
    )
    # Passes role gate: business validation/state response, not 401/403.
    assert client.post("/api/scam/models/config", json={}).status_code not in (401, 403)
    assert client.get("/api/scam/models").status_code == 200
