"""Regression #1400: bank freeze notice generation requires verified officers."""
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


BODY = {
    "transfers": [
        {
            "utr": "UTR1400001",
            "beneficiary_account": "ACC-1400",
            "beneficiary_ifsc": "SBIN0000001",
            "amount": 1000.0,
        }
    ],
}


def test_anonymous_cannot_generate_freeze_notice():
    client = TestClient(app)
    assert client.post("/api/freeze-notice/generate", json=BODY).status_code == 401


def test_officer_passes_gate():
    app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-1", officer_id="OFF-1"
    )
    client = TestClient(app)
    assert client.post("/api/freeze-notice/generate", json=BODY).status_code == 200
