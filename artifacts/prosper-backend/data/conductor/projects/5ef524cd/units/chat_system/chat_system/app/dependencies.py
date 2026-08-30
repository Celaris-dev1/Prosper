from fastapi import Header, HTTPException, status
from sqlalchemy.orm import Session
from .database import SessionLocal

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Mock authentication - replace with real auth_server integration
def get_current_user(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authentication scheme")
    token = authorization.split(" ")[1]
    # In production, verify token with auth_server and extract user_id
    # For now, return a dummy user id derived from token
    return f"user_{token[:8]}"