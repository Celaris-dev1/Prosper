import pytest
from fastapi.testclient import TestClient
from level_system.main import app
from level_system.level_manager import LevelManager
from level_system.models import ProgressUpdate

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_list_levels():
    response = client.get("/levels")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["id"] == "level1"

def test_get_level_valid():
    response = client.get("/levels/level1")
    assert response.status_code == 200
    assert response.json()["name"] == "Tutorial"

def test_get_level_invalid():
    response = client.get("/levels/nonexistent")
    assert response.status_code == 404

def test_get_transitions():
    response = client.get("/levels/level1/transitions")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["to_level"] == "level2"

def test_update_progress_valid():
    update = ProgressUpdate(level_id="level1", checkpoint_id="cp1", completed=True)
    response = client.post("/progress", json=update.dict())
    assert response.status_code == 201
    assert response.json() == {"status": "updated"}

def test_update_progress_invalid_level():
    update = ProgressUpdate(level_id="bad", completed=True)
    response = client.post("/progress", json=update.dict())
    assert response.status_code == 400

def test_get_progress():
    # First update
    update = ProgressUpdate(level_id="level1", checkpoint_id="cp1", completed=True)
    client.post("/progress", json=update.dict())
    response = client.get("/progress/level1")
    assert response.status_code == 200
    assert response.json()["completed"] == True

def test_check_transition_allowed():
    # Mark level1 completed
    update = ProgressUpdate(level_id="level1", completed=True)
    client.post("/progress", json=update.dict())
    response = client.get("/transition/level1/level2")
    assert response.status_code == 200
    assert response.json()["allowed"] == True

def test_check_transition_not_allowed():
    response = client.get("/transition/level1/level2")
    assert response.status_code == 200
    assert response.json()["allowed"] == False

def test_level_manager_direct():
    manager = LevelManager()
    level = manager.get_level("level1")
    assert level is not None
    assert level.camera_bounds.width == 640
    assert len(level.checkpoints) == 1
    assert manager.can_transition("level1", "level2") == False
    manager.update_progress(ProgressUpdate(level_id="level1", completed=True))
    assert manager.can_transition("level1", "level2") == True