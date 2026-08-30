import os
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from database import init_db, create_user, get_user_by_username
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    blacklist_token,
    get_current_user,
    JWTError,
)
from rate_limit import check_rate_limit

# Rate limit configuration
LOGIN_RATE_LIMIT = int(os.getenv("LOGIN_RATE_LIMIT", "5"))
LOGIN_RATE_WINDOW = int(os.getenv("LOGIN_RATE_WINDOW", "60"))  # seconds
GENERAL_RATE_LIMIT = int(os.getenv("GENERAL_RATE_LIMIT", "10"))
GENERAL_RATE_WINDOW = int(os.getenv("GENERAL_RATE_WINDOW", "60"))

app = FastAPI(title="Celaris Auth Server", version="1.0.0")

# Pydantic models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern="^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=8, max_length=128)

class UserLogin(BaseModel):
    username: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: int
    username: str

# Startup / shutdown
@app.on_event("startup")
def on_startup():
    init_db()

# Rate limiting dependency
def rate_limit_dependency(limit: int, window: int):
    def dependency(request: Request):
        ip = request.client.host
        endpoint = request.url.path
        if not check_rate_limit(ip, endpoint, limit, window):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later."
            )
    return dependency

# Endpoints
@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED,
          dependencies=[Depends(rate_limit_dependency(GENERAL_RATE_LIMIT, GENERAL_RATE_WINDOW))])
def register(user: UserCreate):
    if get_user_by_username(user.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    hashed = hash_password(user.password)
    new_user = create_user(user.username, hashed)
    return UserResponse(**new_user)

@app.post("/login", response_model=TokenResponse,
          dependencies=[Depends(rate_limit_dependency(LOGIN_RATE_LIMIT, LOGIN_RATE_WINDOW))])
def login(user: UserLogin):
    db_user = get_user_by_username(user.username)
    if not db_user or not verify_password(user.password, db_user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token({"sub": str(db_user["id"])})
    refresh_token = create_refresh_token({"sub": str(db_user["id"])})
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/refresh", response_model=TokenResponse,
          dependencies=[Depends(rate_limit_dependency(GENERAL_RATE_LIMIT, GENERAL_RATE_WINDOW))])
def refresh(refresh_request: RefreshRequest):
    try:
        payload = decode_token(refresh_request.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=400, detail="Invalid token type")
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=400, detail="Invalid token payload")
        # Optionally blacklist the old refresh token (rotation)
        blacklist_token(refresh_request.refresh_token)
        access_token = create_access_token({"sub": user_id})
        new_refresh_token = create_refresh_token({"sub": user_id})
        return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

@app.post("/logout", status_code=status.HTTP_200_OK,
          dependencies=[Depends(rate_limit_dependency(GENERAL_RATE_LIMIT, GENERAL_RATE_WINDOW))])
def logout(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = auth_header.split(" ")[1]
    # Validate token (will raise if invalid)
    try:
        get_current_user(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    blacklist_token(token)
    return {"message": "Successfully logged out"}

@app.get("/health", status_code=status.HTTP_200_OK)
def health():
    return {"status": "ok"}