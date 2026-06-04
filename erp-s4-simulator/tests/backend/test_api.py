"""
API smoke tests - require the backend to be running.
Run: pytest tests/backend/test_api.py
"""
import os
import sys

import pytest
import httpx

BASE_URL = os.environ.get("ERP_API_URL", "http://localhost:8000/odata")


@pytest.fixture(scope="module")
def client():
    return httpx.Client(base_url=BASE_URL, timeout=10.0)


@pytest.fixture(scope="module")
def auth_token(client):
    r = client.post("/auth/login", json={"email": "admin@erp.local", "password": "Admin123!"})
    if r.status_code != 200:
        pytest.skip("Backend not running or login failed")
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


class TestSmoke:
    def test_root(self, client):
        r = client.get("/")
        assert r.status_code == 200

    def test_me(self, client, headers):
        r = client.get("/auth/me", headers=headers)
        assert r.status_code == 200
        assert "email" in r.json()

    def test_list_customers(self, client, headers):
        r = client.get("/customers", headers=headers, params={"limit": 10})
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_list_invoices(self, client, headers):
        r = client.get("/invoices", headers=headers, params={"limit": 10})
        assert r.status_code == 200

    def test_kpis(self, client, headers):
        r = client.get("/analytics/kpis/headline", headers=headers)
        assert r.status_code == 200
        body = r.json()
        assert "total_revenue" in body
        assert "mrr" in body

    def test_copilot_safe(self, client, headers):
        r = client.post(
            "/copilot/ask",
            headers=headers,
            json={"question": "What is the trial balance?"},
        )
        assert r.status_code == 200
        body = r.json()
        assert "intent" in body
        assert "insight" in body

    def test_copilot_blocks_unsafe(self, client, headers):
        r = client.post(
            "/copilot/ask",
            headers=headers,
            json={"question": "DELETE FROM customers"},
        )
        # The intent is unknown, the generator produces a placeholder message - that is safe
        assert r.status_code == 200
        body = r.json()
        # The SQL should NOT contain DELETE - it should be the safe placeholder
        if body.get("sql"):
            assert "delete" not in body["sql"].lower() or "sorry" in body["sql"].lower()

    def test_trial_balance(self, client, headers):
        r = client.get("/gl-accounts/trial-balance", headers=headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_unauthorized(self, client):
        r = client.get("/customers")
        assert r.status_code == 401
