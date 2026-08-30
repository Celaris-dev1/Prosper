from fastapi import FastAPI, HTTPException, status
from typing import List
from models import Asset, CreateAssetRequest, UpdateAssetRequest, AssetManifest, ManifestValidationResult
from service import AssetService

app = FastAPI(title="Asset Manifest Service", version="1.0.0")
service = AssetService()

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/assets", response_model=List[Asset])
def list_assets():
    return service.list_assets()

@app.post("/assets", response_model=Asset, status_code=status.HTTP_201_CREATED)
def create_asset(request: CreateAssetRequest):
    return service.create_asset(request)

@app.get("/assets/{asset_id}", response_model=Asset)
def get_asset(asset_id: str):
    asset = service.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset

@app.put("/assets/{asset_id}", response_model=Asset)
def update_asset(asset_id: str, request: UpdateAssetRequest):
    asset = service.update_asset(asset_id, request)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset

@app.delete("/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(asset_id: str):
    if not service.delete_asset(asset_id):
        raise HTTPException(status_code=404, detail="Asset not found")
    return None

@app.get("/manifest", response_model=AssetManifest)
def get_manifest():
    return service.generate_manifest()

@app.post("/manifest/validate", response_model=ManifestValidationResult)
def validate_manifest(manifest: AssetManifest):
    return service.validate_manifest(manifest)