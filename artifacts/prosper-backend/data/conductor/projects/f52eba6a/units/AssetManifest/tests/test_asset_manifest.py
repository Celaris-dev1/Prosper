import pytest
from fastapi.testclient import TestClient
from main import app
from models import AssetManifest, Asset

client = TestClient(app)

@pytest.fixture(autouse=True)
def clear_assets():
    # Reset the service state before each test
    from main import service
    service._assets.clear()
    yield

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_create_asset():
    payload = {
        "name": "player_model",
        "asset_type": "model",
        "path": "models/player.fbx",
        "size": 1024,
        "sha256": "a" * 64
    }
    response = client.post("/assets", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "player_model"
    assert data["asset_type"] == "model"
    assert "id" in data

def test_get_asset_not_found():
    response = client.get("/assets/nonexistent")
    assert response.status_code == 404

def test_update_asset():
    # Create first
    payload = {
        "name": "player_model",
        "asset_type": "model",
        "path": "models/player.fbx",
        "size": 1024,
        "sha256": "a" * 64
    }
    create_resp = client.post("/assets", json=payload)
    asset_id = create_resp.json()["id"]
    update_payload = {"name": "player_model_v2"}
    response = client.put(f"/assets/{asset_id}", json=update_payload)
    assert response.status_code == 200
    assert response.json()["name"] == "player_model_v2"

def test_delete_asset():
    payload = {
        "name": "temp",
        "asset_type": "texture",
        "path": "textures/temp.png",
        "size": 100,
        "sha256": "b" * 64
    }
    create_resp = client.post("/assets", json=payload)
    asset_id = create_resp.json()["id"]
    response = client.delete(f"/assets/{asset_id}")
    assert response.status_code == 204
    get_resp = client.get(f"/assets/{asset_id}")
    assert get_resp.status_code == 404

def test_generate_manifest():
    # Add two assets
    for i in range(2):
        payload = {
            "name": f"asset_{i}",
            "asset_type": "texture",
            "path": f"textures/{i}.png",
            "size": 100 + i,
            "sha256": f"{i}" * 64
        }
        client.post("/assets", json=payload)
    response = client.get("/manifest")
    assert response.status_code == 200
    data = response.json()
    assert data["version"] == "1.0"
    assert len(data["assets"]) == 2

def test_validate_manifest_valid():
    # Create one asset
    payload = {
        "name": "asset",
        "asset_type": "model",
        "path": "models/asset.fbx",
        "size": 100,
        "sha256": "c" * 64
    }
    create_resp = client.post("/assets", json=payload)
    asset = create_resp.json()
    manifest = AssetManifest(assets=[Asset(**asset)])
    response = client.post("/manifest/validate", json=manifest.dict())
    assert response.status_code == 200
    assert response.json()["valid"] is True

def test_validate_manifest_missing():
    # Create one asset, then validate a manifest with a different asset
    payload = {
        "name": "asset",
        "asset_type": "model",
        "path": "models/asset.fbx",
        "size": 100,
        "sha256": "c" * 64
    }
    client.post("/assets", json=payload)
    fake_asset = Asset(
        id="fake",
        name="fake",
        asset_type="model",
        path="models/fake.fbx",
        size=10,
        sha256="d" * 64,
        created_at="2023-01-01T00:00:00Z",
        updated_at="2023-01-01T00:00:00Z"
    )
    manifest = AssetManifest(assets=[fake_asset])
    response = client.post("/manifest/validate", json=manifest.dict())
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is False
    assert "fake" in data["missing"]