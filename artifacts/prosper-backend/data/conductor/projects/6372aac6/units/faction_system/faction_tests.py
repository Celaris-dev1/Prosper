import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from persistence_layer import Base
from .faction_api import app, get_db
from .faction_models import Faction, Territory, FactionType, ReputationLevel, DiplomacyStatus

# Setup test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_create_faction():
    response = client.post("/factions", json={"name": "TestFaction", "type": "guild"})
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "TestFaction"
    assert data["type"] == "guild"

def test_add_member():
    # Create faction
    resp = client.post("/factions", json={"name": "Faction1", "type": "nation"})
    faction_id = resp.json()["id"]
    # Add member
    resp = client.post(f"/factions/{faction_id}/members?user_id=123")
    assert resp.status_code == 200
    assert 123 in resp.json()["members"]

def test_set_reputation():
    # Create two factions
    f1 = client.post("/factions", json={"name": "F1", "type": "guild"}).json()
    f2 = client.post("/factions", json={"name": "F2", "type": "guild"}).json()
    # Set reputation
    resp = client.put(f"/factions/{f1['id']}/reputation/{f2['id']}", json={"level": "allied"})
    assert resp.status_code == 200
    assert resp.json()["reputation"][str(f2["id"])] == 2  # allied value

def test_claim_territory():
    # Create faction
    f = client.post("/factions", json={"name": "F", "type": "squad"}).json()
    # Create territory
    t = client.post("/territories", json={"name": "T"}).json()
    # Claim
    resp = client.put(f"/territories/{t['id']}/claim?faction_id={f['id']}")
    assert resp.status_code == 200
    assert resp.json()["controlling_faction_id"] == f["id"]

def test_contest_and_resolve():
    # Create factions
    f1 = client.post("/factions", json={"name": "F1", "type": "guild"}).json()
    f2 = client.post("/factions", json={"name": "F2", "type": "guild"}).json()
    # Create territory
    t = client.post("/territories", json={"name": "T"}).json()
    # Claim by f1
    client.put(f"/territories/{t['id']}/claim?faction_id={f1['id']}")
    # Contest by f2
    resp = client.put(f"/territories/{t['id']}/contest?faction_id={f2['id']}")
    assert resp.status_code == 200
    assert f2["id"] in resp.json()["contested_by"]
    # Resolve in favor of f2
    resp = client.put(f"/territories/{t['id']}/resolve?winner_faction_id={f2['id']}")
    assert resp.status_code == 200
    assert resp.json()["controlling_faction_id"] == f2["id"]
    assert resp.json()["contested_by"] == []