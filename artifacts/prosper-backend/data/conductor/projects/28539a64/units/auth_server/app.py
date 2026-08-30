import os
from fastapi import FastAPI, HTTPException, Depends, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from models import UserCreate, UserLogin, TokenResponse, RefreshRequest, LogoutRequest
import auth
import database

# Initialize database
database.init_db()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Auth Server", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/auth/register", response_model=TokenResponse)
@limiter.limit("5/minute")
def register(request: Request, user_data: UserCreate):
    # Check if username or email already exists
    if database.get_user_by_username(user_data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if database.get_user_by_email(user_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    password_hash = auth.hash_password(user_data.password)
    user_id = database.create_user(user_data.username, user_data.email, password_hash)

    access_token = auth.create_access_token(user_id)
    refresh_token = auth.create_refresh_token(user_id)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/auth/login", response_model=TokenResponse)
@limiter.limit("5/minute")
def login(request: Request, login_data: UserLogin):
    user = database.get_user_by_username(login_data.username)
    if not user or not auth.verify_password(login_data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = auth.create_access_token(user["id"])
    refresh_token = auth.create_refresh_token(user["id"])
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@app.post("/auth/refresh", response_model=TokenResponse)
@limiter.limit("10/minute")
def refresh(request: Request, refresh_data: RefreshRequest):
    payload = auth.decode_token(refresh_data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = int(payload["sub"])
    # Optionally revoke the old refresh token
    auth.revoke_token(refresh_data.refresh_token)

    access_token = auth.create_access_token(user_id)
    new_refresh_token = auth.create_refresh_token(user_id)
    return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)

@app.post("/auth/logout", status_code=204)
@limiter.limit("10/minute")
def logout(request: Request, logout_data: LogoutRequest):
    payload = auth.decode_token(logout_data.access_token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid access token")
    auth.revoke_token(logout_data.access_token)
    return None

@app.get("/health")
def health():
    return {"status": "ok"}