"""Basic smoke tests for the Customer Data API.

Uses fakeredis so the suite runs without a live Redis server.
"""

import fakeredis
from fastapi.testclient import TestClient

from app.main import create_app

ACME_KEY = "acme-test-key-001"


def make_client():
    fake = fakeredis.FakeRedis(decode_responses=True)
    return TestClient(create_app(redis_client=fake))


def test_health_returns_200():
    client = make_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_acme_under_its_limit_passes():
    client = make_client()
    for _ in range(5):
        resp = client.get("/v1/data", headers={"X-API-Key": ACME_KEY})
        assert resp.status_code == 200
        assert resp.json()["count"] == 2


def test_missing_api_key_is_rejected():
    client = make_client()
    resp = client.get("/v1/data")
    assert resp.status_code == 401
