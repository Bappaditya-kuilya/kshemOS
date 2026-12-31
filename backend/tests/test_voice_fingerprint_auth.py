"""Regression test #1436: voice fingerprint endpoints require authentication."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers import voice_fingerprint
from app.security import Principal, get_current_principal


def test_extract_voiceprint_requires_auth():
    """Anonymous POST /api/voice-fingerprint/extract must return 401."""
    test_app = FastAPI()
    test_app.include_router(voice_fingerprint.router)
    client = TestClient(test_app)

    resp = client.post(
        "/api/voice-fingerprint/extract",
        json={"audio_base64": "dGVzdA=="},
    )
    assert resp.status_code == 401


def test_match_voiceprint_requires_auth():
    """Anonymous POST /api/voice-fingerprint/match must return 401."""
    test_app = FastAPI()
    test_app.include_router(voice_fingerprint.router)
    client = TestClient(test_app)

    resp = client.post(
        "/api/voice-fingerprint/match",
        json={"embedding": [0.0] * 128},
    )
    assert resp.status_code == 401


def test_authenticated_extract_works():
    """Authenticated officer can extract voiceprint features."""
    test_app = FastAPI()
    test_app.include_router(voice_fingerprint.router)
    test_app.dependency_overrides[get_current_principal] = lambda: Principal(
        role="officer", subject="OFF-001", officer_id="OFF-001"
    )
    client = TestClient(test_app)

    resp = client.post(
        "/api/voice-fingerprint/extract",
        json={"audio_base64": "dGVzdA=="},
    )
    assert resp.status_code == 200
