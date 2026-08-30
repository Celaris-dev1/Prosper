from fastapi import FastAPI, Depends, HTTPException, status, Header, Request
from sqlalchemy.orm import Session
from typing import List
from database import SessionLocal, engine, Base
from models import Asset
from schemas import AssetCreate, AssetUpdate, AssetOut
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import os

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Asset Manifest Service", version="1.0.0")

# Rate limiting setup
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Authentication
API_KEY = os.getenv("ASSET_MANIFEST_API_KEY")
if not API_KEY:
    raise RuntimeError("ASSET_MANIFEST_API_KEY environment variable must be set")

def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    return x_api_key

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/manifest", response_model=List[AssetOut], dependencies=[Depends(verify_api_key)])
@limiter.limit("100/minute")
def get_manifest(request: Request, db: Session = Depends(get_db)):
    assets = db.query(Asset).all()
    return assets

@app.get("/manifest/{asset_id}", response_model=AssetOut, dependencies=[Depends(verify_api_key)])
@limiter.limit("100/minute")
def get_asset(request: Request, asset_id: int, db: Session = Depends(get_db)):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset

@app.post("/manifest", response_model=AssetOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_api_key)])
@limiter.limit("20/minute")
def create_asset(request: Request, asset: AssetCreate, db: Session = Depends(get_db)):
    db_asset = Asset(**asset.dict())
    db.add(db_asset)
    db.commit()
    db.refresh(db_asset)
    return db_asset

@app.put("/manifest/{asset_id}", response_model=AssetOut, dependencies=[Depends(verify_api_key)])
@limiter.limit("20/minute")
def update_asset(request: Request, asset_id: int, asset_update: AssetUpdate, db: Session = Depends(get_db)):
    db_asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not db_asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    for field, value in asset_update.dict(exclude_unset=True).items():
        setattr(db_asset, field, value)
    db.commit()
    db.refresh(db_asset)
    return db_asset

@app.delete("/manifest/{asset_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(verify_api_key)])
@limiter.limit("20/minute")
def delete_asset(request: Request, asset_id: int, db: Session = Depends(get_db)):
    db_asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not db_asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    db.delete(db_asset)
    db.commit()
    return None

@app.get("/health", dependencies=[Depends(verify_api_key)])
@limiter.limit("100/minute")
def health_check(request: Request):
    return {"status": "ok"}