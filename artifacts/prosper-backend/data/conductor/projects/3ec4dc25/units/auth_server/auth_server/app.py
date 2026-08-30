from fastapi import FastAPI, Depends, HTTPException, status, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from .models import UserCreate, UserLogin, TokenResponse, RefreshRequest
from .auth import hash_password, verify_password, create_access_token, create_refresh_token, decode_token, blacklist_token, get_current_user
from .config import settings

# In-memory user store (prototype only)
users = {}

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Auth Server")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_register)
def register(request: Request, user: UserCreate):
    if user.username in users:
        raise HTTPException(status_code=400, detail="Username already exists")
    hashed = hash_password(user.password)
    users[user.username] = {"password": hashed}
    access = create_access_token(user.username)
    refresh = create_refresh_token(user.username)
    return TokenResponse(access_token=access, refresh_token=refresh)

@app.post("/login", response_model=TokenResponse)
@limiter.limit(settings.rate_limit_login)
def login(request: Request, user: UserLogin):
    if user.username not in users:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user.password, users[user.username]["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access = create_access_token(user.username)
    refresh = create_refresh_token(user.username)
    return TokenResponse(access_token=access, refresh_token=refresh)

@app.post("/refresh", response_model=TokenResponse)
@limiter.limit(settings.rate_limit_refresh)
def refresh(request: Request, refresh_req: RefreshRequest):
    payload = decode_token(refresh_req.refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Not a refresh token")
    username = payload["sub"]
    if username not in users:
        raise HTTPException(status_code=401, detail="User not found")
    access = create_access_token(username)
    refresh = create_refresh_token(username)
    return TokenResponse(access_token=access, refresh_token=refresh)

@app.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.rate_limit_logout)
def logout(request: Request, current_user: str = Depends(get_current_user)):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = auth_header.split(" ")[1]
    blacklist_token(token)
    return None

@app.get("/health")
def health():
    return {"status": "ok"}