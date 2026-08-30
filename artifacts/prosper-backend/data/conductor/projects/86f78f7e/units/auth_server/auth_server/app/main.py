from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .models import RegisterRequest, LoginRequest, RefreshRequest, TokenResponse, MessageResponse
from .auth import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    decode_token, blacklist_token, is_token_blacklisted
)
from .database import db
import time
from typing import Dict, List

app = FastAPI(title="Auth Server", version="1.0.0")

security = HTTPBearer()

# Simple in-memory rate limiter
class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, List[float]] = {}

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        if key not in self.requests:
            self.requests[key] = []
        # Remove old timestamps
        self.requests[key] = [t for t in self.requests[key] if now - t < self.window_seconds]
        if len(self.requests[key]) >= self.max_requests:
            return False
        self.requests[key].append(now)
        return True

# Rate limits: 5 per minute for register/login, 10 per minute for refresh
register_limiter = RateLimiter(5, 60)
login_limiter = RateLimiter(5, 60)
refresh_limiter = RateLimiter(10, 60)

def get_client_ip(request: Request) -> str:
    return request.client.host

def require_auth(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        if is_token_blacklisted(token):
            raise HTTPException(status_code=401, detail="Token has been revoked")
        return payload["sub"]
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.post("/register", response_model=TokenResponse, status_code=201)
def register(request: RegisterRequest, req: Request):
    ip = get_client_ip(req)
    if not register_limiter.is_allowed(ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    if db.get_user(request.username):
        raise HTTPException(status_code=409, detail="Username already exists")
    password_hash = hash_password(request.password)
    db.add_user(request.username, password_hash)
    access_token = create_access_token(request.username)
    refresh_token = create_refresh_token(request.username)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, req: Request):
    ip = get_client_ip(req)
    if not login_limiter.is_allowed(ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    user = db.get_user(request.username)
    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(request.username)
    refresh_token = create_refresh_token(request.username)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/refresh", response_model=TokenResponse)
def refresh(request: RefreshRequest, req: Request):
    ip = get_client_ip(req)
    if not refresh_limiter.is_allowed(ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    try:
        payload = decode_token(request.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        if is_token_blacklisted(request.refresh_token):
            raise HTTPException(status_code=401, detail="Token has been revoked")
        username = payload["sub"]
        access_token = create_access_token(username)
        refresh_token = create_refresh_token(username)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@app.post("/logout", response_model=MessageResponse)
def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        blacklist_token(token)
        return MessageResponse(message="Successfully logged out")
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.get("/health")
def health():
    return {"status": "ok"}