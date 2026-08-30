import os
import pytest
from fastapi.testclient import TestClient
from combat_service import app, player_store, rate_limit_store

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_state():
    player_store.clear()
    rate_limit_store.clear()
    yield
    player_store.clear()
    rate_limit_store.clear()

def test_register_player():
    response = client.post("/combat/register", json={"player_id": "p1", "health": 100, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    assert response.status_code == 200
    assert response.json()["player_id"] == "p1"

def test_attack_success():
    client.post("/combat/register", json={"player_id": "p1", "health": 100, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    client.post("/combat/register", json={"player_id": "p2", "health": 100, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    response = client.post("/combat/attack", json={"attacker_id": "p1", "defender_id": "p2", "weapon_power": 0}, headers={"X-API-Key": "dev-key"})
    assert response.status_code == 200
    data = response.json()
    assert data["damage_dealt"] == 5  # 10 - 5
    assert data["defender_health_after"] == 95
    assert data["defender_alive"] == True

def test_attack_dead_defender():
    client.post("/combat/register", json={"player_id": "p1", "health": 100, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    client.post("/combat/register", json={"player_id": "p2", "health": 0, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    response = client.post("/combat/attack", json={"attacker_id": "p1", "defender_id": "p2", "weapon_power": 0}, headers={"X-API-Key": "dev-key"})
    assert response.status_code == 400

def test_heal():
    client.post("/combat/register", json={"player_id": "p1", "health": 50, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    response = client.post("/combat/heal", json={"player_id": "p1", "heal_amount": 30}, headers={"X-API-Key": "dev-key"})
    assert response.status_code == 200
    assert response.json()["health_after"] == 80

def test_heal_over_max():
    client.post("/combat/register", json={"player_id": "p1", "health": 90, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    response = client.post("/combat/heal", json={"player_id": "p1", "heal_amount": 50}, headers={"X-API-Key": "dev-key"})
    assert response.status_code == 200
    assert response.json()["health_after"] == 100

def test_auth_required():
    response = client.post("/combat/register", json={"player_id": "p1", "health": 100, "max_health": 100, "attack_power": 10, "defense": 5})
    assert response.status_code == 401

def test_invalid_input():
    response = client.post("/combat/register", json={"player_id": "p1", "health": -1, "max_health": 100, "attack_power": 10, "defense": 5}, headers={"X-API-Key": "dev-key"})
    assert response.status_code == 422

def test_rate_limit():
    for _ in range(11):
        response = client.get("/combat/status/nonexistent", headers={"X-API-Key": "dev-key"})
    assert response.status_code == 429