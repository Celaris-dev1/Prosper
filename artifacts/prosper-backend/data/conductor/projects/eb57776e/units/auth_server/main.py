from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional
import time
from collections import defaultdict
from config import settings
from database import init_db, create_user, get_user_by_username, get_user_by_id
from auth import hash_password, verify_password, create_access_token, create_refresh_token, decode_token, blacklist_token, is_token_blacklisted

app = FastAPI(title="Auth Server")
security = HTTPBearer()

# Initialize DB on startup
@app.on_event("startup")
def on_startup():
    init_db()

# Simple in-memory rate limiter (per IP per endpoint)
rate_limit_store = defaultdict(list)

def rate_limit(limit: int, window_seconds: int = 60):
    async def dependency(request: Request):
        client_ip = request.client.host
        now = time.time()
        # Clean old entries
        rate_limit_store[client_ip] = [t for t in rate_limit_store[client_ip] if now - t < window_seconds]
        if len(rate_limit_store[client_ip]) >= limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        rate_limit_store[client_ip].append(now)
    return dependency

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)

class LoginRequest(BaseModel):
    username: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class LogoutRequest(BaseModel):
    access_token: str

@app.post("/register", status_code=201, dependencies=[Depends(rate_limit(settings.RATE_LIMIT_REGISTER))])
async def register(body: RegisterRequest):
    if get_user_by_username(body.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    password_hash = hash_password(body.password)
    user_id = create_user(body.username, password_hash)
    access_token = create_access_token(user_id, body.username)
    refresh_token = create_refresh_token(user_id, body.username)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@app.post("/login", dependencies=[Depends(rate_limit(settings.RATE_LIMIT_LOGIN))])
async def login(body: LoginRequest):
    user = get_user_by_username(body.username)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(user["id"], user["username"])
    refresh_token = create_refresh_token(user["id"], user["username"])
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@app.post("/refresh")
async def refresh(body: RefreshRequest):
    try:
        payload = decode_token(body.refresh_token, expected_type="refresh")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user_id = int(payload["sub"])
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    access_token = create_access_token(user["id"], user["username"])
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/logout")
async def logout(body: LogoutRequest):
    try:
        payload = decode_token(body.access_token, expected_type="access")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid access token")
    blacklist_token(body.access_token)
    return {"message": "Logged out"}

# Dependency to get current user from access token
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    if is_token_blacklisted(token):
        raise HTTPException(status_code=401, detail="Token has been revoked")
    try:
        payload = decode_token(token, expected_type="access")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid access token")
    user_id = int(payload["sub"])
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

@app.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"id": user["id"], "username": user["username"]}

@app.get("/health")
async def health():
    return {"status": "ok"}