import os
import time
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from jose import JWTError

from database import init_db, create_user, get_user_by_username, get_user_by_email, get_user_by_id
from auth import hash_password, verify_password, create_access_token, create_refresh_token, decode_token, blacklist_token

# Rate limiting configuration
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))

# In-memory rate limit store: { (ip, path): [timestamps] }
_rate_store = {}

def rate_limit(request: Request):
    key = (request.client.host, request.url.path)
    now = time.time()
    timestamps = _rate_store.get(key, [])
    # Remove old timestamps
    timestamps = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
    if len(timestamps) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Too many requests")
    timestamps.append(now)
    _rate_store[key] = timestamps

app = FastAPI(title="Auth Server", version="1.0.0")
security = HTTPBearer()

@app.on_event("startup")
def on_startup():
    init_db()

# Pydantic models
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern="^[a-zA-Z0-9_]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

class LoginRequest(BaseModel):
    username: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class LogoutRequest(BaseModel):
    token: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: str

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return dict(user)

@app.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit)])
def register(req: RegisterRequest):
    if get_user_by_username(req.username):
        raise HTTPException(status_code=409, detail="Username already taken")
    if get_user_by_email(req.email):
        raise HTTPException(status_code=409, detail="Email already registered")
    password_hash = hash_password(req.password)
    user_id = create_user(req.username, req.email, password_hash)
    return {"id": user_id, "username": req.username, "email": req.email}

@app.post("/login", dependencies=[Depends(rate_limit)])
def login(req: LoginRequest):
    user = get_user_by_username(req.username)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(str(user["id"]))
    refresh_token = create_refresh_token(str(user["id"]))
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

@app.post("/refresh", dependencies=[Depends(rate_limit)])
def refresh(req: RefreshRequest):
    try:
        payload = decode_token(req.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    new_access = create_access_token(str(user_id))
    return {"access_token": new_access, "token_type": "bearer"}

@app.post("/logout", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(rate_limit)])
def logout(req: LogoutRequest):
    blacklist_token(req.token)
    return None

@app.get("/me", response_model=UserResponse)
def me(current_user: dict = Depends(get_current_user)):
    return current_user