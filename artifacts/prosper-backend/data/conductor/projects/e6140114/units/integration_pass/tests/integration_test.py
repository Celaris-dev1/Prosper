"""Integration test: verifies all routers are importable and health endpoint works."""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_all_routers_registered():
    # Ensure each prefix is present in the app routes
    paths = [route.path for route in app.routes]
    expected_prefixes = [
        "/api/auth",
        "/api/players",
        "/api/combat",
        "/api/enemies",
        "/api/inventory",
        "/api/economy",
        "/api/balance",
        "/api/world",
    ]
    for prefix in expected_prefixes:
        assert any(path.startswith(prefix) for path in paths), f"Missing router prefix: {prefix}"

def test_auth_required_on_protected_endpoint():
    # Access a protected endpoint without token should return 403/401
    response = client.get("/api/players/me")
    assert response.status_code in (401, 403)