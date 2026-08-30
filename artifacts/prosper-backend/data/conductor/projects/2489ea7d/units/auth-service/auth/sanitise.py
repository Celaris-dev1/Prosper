"""Input sanitisation utilities to prevent XSS and injection attacks."""
import re
from typing import Any, Dict

# Strip dangerous HTML/script tags
_SCRIPT_PATTERN = re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL)
_TAG_PATTERN = re.compile(r'<[^>]*>', re.IGNORECASE)

def sanitise_string(value: str) -> str:
    """Remove script tags and strip remaining HTML tags."""
    value = _SCRIPT_PATTERN.sub('', value)
    value = _TAG_PATTERN.sub('', value)
    # Remove null bytes and control characters
    return ''.join(ch for ch in value if ord(ch) >= 32 or ch == '\n')

def sanitise_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively sanitise string values in a dictionary."""
    if not isinstance(data, dict):
        return data
    sanitised = {}
    for key, value in data.items():
        if isinstance(value, str):
            sanitised[key] = sanitise_string(value)
        elif isinstance(value, dict):
            sanitised[key] = sanitise_dict(value)
        elif isinstance(value, list):
            sanitised[key] = [sanitise_dict(item) if isinstance(item, dict) else sanitise_string(item) if isinstance(item, str) else item for item in value]
        else:
            sanitised[key] = value
    return sanitised
=== FILE: auth/rate_limit.py ===
"""In-memory rate limiting with sliding window."""
import time
from typing import Dict, List, Tuple
from fastapi import HTTPException, Request

class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, List[float]] = {}

    def _cleanup(self, key: str, now: float):
        """Remove timestamps older than the window."""
        if key in self._requests:
            self._requests[key] = [t for t in self._requests[key] if now - t < self.window_seconds]
            if not self._requests[key]:
                del self._requests[key]

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        self._cleanup(key, now)
        if key not in self._requests:
            self._requests[key] = [now]
            return True
        if len(self._requests[key]) >= self.max_requests:
            return False
        self._requests[key].append(now)
        return True

    def check(self, key: str):
        if not self.is_allowed(key):
            raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again later.")

# Global rate limiter instances (per endpoint group)
auth_limiter = RateLimiter(max_requests=5, window_seconds=60)   # 5/min for auth endpoints
refresh_limiter = RateLimiter(max_requests=10, window_seconds=60) # 10/min for refresh
me_limiter = RateLimiter(max_requests=30, window_seconds=60)    # 30/min for /me

def get_client_ip(request: Request) -> str:
    """Extract client IP from request headers or direct connection."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
=== FILE: auth/rbac.py ===
"""Role-Based Access Control (RBAC) dependency."""
from fastapi import Depends, HTTPException
from .middleware import get_current_user
from .models import User  # We'll define User in middleware or a models file

def require_role(*roles: str):
    """Dependency factory that checks if current user has one of the required roles."""
    def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker
=== FILE: auth/middleware.py ===
"""JWT authentication and middleware utilities."""
import os
import jwt
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from .models import User  # We'll define a lightweight User model here

# Security configuration from environment
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)

# Simple in-memory user store (replace with DB in production)
# For demo we use a dict; in real code this would be a database query.
# We'll define a User dataclass.
from dataclasses import dataclass

@dataclass
class User:
    id: int
    username: str
    hashed_password: str
    role: str = "player"

# Mock users (in production, query DB)
_users_db = {
    "admin": User(id=1, username="admin", hashed_password=pwd_context.hash("adminpass"), role="admin"),
    "player1": User(id=2, username="player1", hashed_password=pwd_context.hash("playerpass"), role="player"),
}

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_token(data: dict, expires_delta: timedelta) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + expires_delta
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_access_token(user: User) -> str:
    return create_token(
        {"sub": user.username, "role": user.role, "type": "access"},
        timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

def create_refresh_token(user: User) -> str:
    return create_token(
        {"sub": user.username, "role": user.role, "type": "refresh"},
        timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    )

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    user = _users_db.get(username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def get_refresh_token_user(token: str) -> User:
    payload = decode_token(token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    user = _users_db.get(username)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user
=== FILE: auth/cors.py ===
"""CORS configuration."""
import os
from fastapi.middleware.cors import CORSMiddleware

def setup_cors(app):
    allowed_origins = os.getenv("CORS_ORIGINS", "http://localhost:8080").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,  # Using Authorization header, not cookies
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
=== FILE: auth/main.py ===
"""FastAPI application for authentication and security."""
import os
from datetime import timedelta
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, Request
from pydantic import BaseModel, Field, EmailStr
from .middleware import (
    verify_password, get_password_hash, create_access_token, create_refresh_token,
    get_current_user, get_refresh_token_user, User, _users_db
)
from .sanitise import sanitise_dict
from .rate_limit import auth_limiter, refresh_limiter, me_limiter, get_client_ip
from .cors import setup_cors

app = FastAPI(title="Auth Service", version="1.0.0")
setup_cors(app)

# Pydantic models
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)
    email: EmailStr

class LoginRequest(BaseModel):
    username: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class UserOut(BaseModel):
    id: int
    username: str
    role: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# Sanitisation middleware
@app.middleware("http")
async def sanitise_request(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH"):
        # Read body, sanitise, and replace
        body = await request.body()
        if body:
            import json
            try:
                data = json.loads(body)
                sanitised = sanitise_dict(data)
                # Rebuild request with sanitised body
                request._body = json.dumps(sanitised).encode()
            except Exception:
                pass
    response = await call_next(request)
    return response

# Endpoints
@app.post("/auth/register", response_model=UserOut, status_code=201)
async def register(req: RegisterRequest, request: Request):
    client_ip = get_client_ip(request)
    auth_limiter.check(f"register:{client_ip}")

    # Sanitise input (defense in depth)
    sanitised = sanitise_dict(req.dict())
    username = sanitised["username"]
    if username in _users_db:
        raise HTTPException(status_code=400, detail="Username already exists")
    hashed = get_password_hash(sanitised["password"])
    new_user = User(id=len(_users_db) + 1, username=username, hashed_password=hashed)
    _users_db[username] = new_user
    return UserOut(id=new_user.id, username=new_user.username, role=new_user.role)

@app.post("/auth/login", response_model=TokenResponse)
async def login(req: LoginRequest, request: Request):
    client_ip = get_client_ip(request)
    auth_limiter.check(f"login:{client_ip}")

    user = _users_db.get(req.username)
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(
        access_token=create_access_token(user),
        refresh_token=create_refresh_token(user)
    )

@app.post("/auth/refresh", response_model=TokenResponse)
async def refresh(req: RefreshRequest, request: Request):
    client_ip = get_client_ip(request)
    refresh_limiter.check(f"refresh:{client_ip}")

    user = get_refresh_token_user(req.refresh_token)
    return TokenResponse(
        access_token=create_access_token(user),
        refresh_token=create_refresh_token(user)
    )

@app.post("/auth/logout", status_code=204)
async def logout(current_user: User = Depends(get_current_user)):
    # In production, invalidate the refresh token server-side.
    # For demo, we just return 204.
    return None

@app.get("/auth/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user), request: Request = None):
    client_ip = get_client_ip(request)
    me_limiter.check(f"me:{client_ip}")
    return UserOut(id=current_user.id, username=current_user.username, role=current_user.role)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok"}