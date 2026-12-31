"""Regression #1405: telephony honeypot freeze-account requires verified officer."""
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


def test_anonymous_cannot_freeze_account():
    client = TestClient(app)
    assert client.post("/api/telephony-honeypot/sessions/HP-1/freeze-account", json={}).status_code == 401


def test_officer_passes_freeze_account_gate():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    # Gate passes: reaches business logic (not 401/403)
    assert client.post("/api/telephony-honeypot/sessions/HP-1/freeze-account", json={}).status_code not in (401, 403)
