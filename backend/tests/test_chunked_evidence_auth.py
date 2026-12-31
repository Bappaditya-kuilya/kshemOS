"""Regression #1398: chunked evidence upload lifecycle requires verified officers."""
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


def test_anonymous_cannot_init_finalize_or_cleanup():
    client = TestClient(app)
    assert client.post("/api/evidence/uploads/init", json={}).status_code == 401
    assert client.post("/api/evidence/uploads/ANY/finalize").status_code == 401
    assert client.get("/api/evidence/uploads/ANY/status").status_code == 401
    assert client.post("/api/evidence/uploads/cleanup").status_code == 401


def test_officer_passes_gate_and_cleans_up():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    # Gate passes: init with valid body reaches business logic (not 401/403).
    r = client.post(
        "/api/evidence/uploads/init",
        json={"filename": "evidence.bin", "total_chunks": 1, "total_size_bytes": 4},
    )
    assert r.status_code not in (401, 403)
    assert client.post("/api/evidence/uploads/cleanup").status_code == 200
