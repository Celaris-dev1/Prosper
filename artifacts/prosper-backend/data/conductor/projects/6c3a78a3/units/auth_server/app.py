import os
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from typing import Optional
import auth
import database

# Initialize stores
user_store = database.UserStore()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Auth Server")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Pydantic models
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32, pattern="^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=8, max_length=128)

    @validator("password")
    def password_strength(cls, v):
        if not any(c.isupper() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one uppercase letter and one digit")
        return v

class LoginRequest(BaseModel):
    username: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class LogoutRequest(BaseModel):
    access_token: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: str
    username: str
    created_at: int

# Helper to get current user from access token
def get_current_user(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = auth_header.split(" ")[1]
    try:
        payload = auth.decode_token(token, expected_type="access")
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    user = user_store.get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

@app.post("/register", response_model=TokenResponse, status_code=201)
@limiter.limit("5/minute")
def register(request: Request, body: RegisterRequest):
    if user_store.get_user_by_username(body.username):
        raise HTTPException(status_code=409, detail="Username already exists")
    password_hash = auth.hash_password(body.password)
    user = user_store.create_user(body.username, password_hash)
    access_token = auth.create_access_token(user["id"], user["username"])
    refresh_token = auth.create_refresh_token(user["id"], user["username"])
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
def login(request: Request, body: LoginRequest):
    user = user_store.get_user_by_username(body.username)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    access_token = auth.create_access_token(user["id"], user["username"])
    refresh_token = auth.create_refresh_token(user["id"], user["username"])
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest):
    try:
        payload = auth.decode_token(body.refresh_token, expected_type="refresh")
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    user = user_store.get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    # Optionally revoke the old refresh token? We'll keep it simple.
    access_token = auth.create_access_token(user["id"], user["username"])
    refresh_token = auth.create_refresh_token(user["id"], user["username"])
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/logout", status_code=204)
def logout(body: LogoutRequest):
    try:
        auth.revoke_token(body.access_token)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    return JSONResponse(status_code=204, content=None)

@app.get("/me", response_model=UserResponse)
def me(user: dict = Depends(get_current_user)):
    return UserResponse(id=user["id"], username=user["username"], created_at=user["created_at"])

# Health check
@app.get("/health")
def health():
    return {"status": "ok"}