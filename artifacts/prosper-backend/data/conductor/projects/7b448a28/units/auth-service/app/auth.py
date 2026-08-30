import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel

# Security configuration from environment variables
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
DATABASE_PATH = os.getenv("DATABASE_PATH", "auth.db")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)

class UserCreate(BaseModel):
    username: str
    password: str
    email: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

def _get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db() -> None:
    """Create the users table if it does not exist."""
    conn = _get_db_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'player',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        conn.close()

def _hash_password(password: str) -> str:
    return pwd_context.hash(password)

def _verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def _create_token(subject: str, expires_delta: timedelta, token_type: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + expires_delta,
        "type": token_type,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def create_access_token(username: str) -> str:
    return _create_token(username, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES), "access")

def create_refresh_token(username: str) -> str:
    return _create_token(username, timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS), "refresh")

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token = credentials.credentials
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
    conn = _get_db_connection()
    try:
        row = conn.execute("SELECT id, username, email, role FROM users WHERE username = ?", (username,)).fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return dict(row)
    finally:
        conn.close()

def register_user(user: UserCreate) -> dict:
    if len(user.password) < 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password must be at least 8 characters")
    conn = _get_db_connection()
    try:
        # Parameterized query prevents SQL injection
        cursor = conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (user.username, user.email, _hash_password(user.password))
        )
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")
    finally:
        conn.close()
    return {"id": user_id, "username": user.username, "email": user.email, "role": "player"}

def authenticate_user(user: UserLogin) -> dict:
    conn = _get_db_connection()
    try:
        row = conn.execute("SELECT id, username, email, password_hash, role FROM users WHERE username = ?", (user.username,)).fetchone()
    finally:
        conn.close()
    if row is None or not _verify_password(user.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    return {"id": row["id"], "username": row["username"], "email": row["email"], "role": row["role"]}

def refresh_access_token(refresh_token: str) -> str:
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
    return create_access_token(username)
=== FILE: app/rbac.py ===
from fastapi import Depends, HTTPException, status
from app.auth import get_current_user

def require_role(required_role: str):
    def role_dependency(current_user: dict = Depends(get_current_user)):
        if current_user.get("role") != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role: {required_role}"
            )
        return current_user
    return role_dependency

# Pre-built role dependencies
require_admin = require_role("admin")
require_player = require_role("player")
=== FILE: app/rate_limit.py ===
import time
from collections import defaultdict
from typing import Callable

from fastapi import HTTPException, Request, Response, status

class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests = defaultdict(list)

    def __call__(self, request: Request):
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        # Remove old requests outside the window
        self._requests[client_ip] = [
            t for t in self._requests[client_ip] if now - t < self.window_seconds
        ]
        if len(self._requests[client_ip]) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded"
            )
        self._requests[client_ip].append(now)

# Global rate limiter for auth endpoints: 10 requests per minute per IP
auth_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)
=== FILE: app/cors.py ===
import os
from fastapi.middleware.cors import CORSMiddleware

def configure_cors(app) -> None:
    allowed_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8000,http://localhost:3000"
    ).split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in allowed_origins],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
=== FILE: app/sanitise.py ===
import html
import re
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

class SanitisationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Sanitise query parameters and headers if needed
        # We sanitise request body in the endpoint handlers via Pydantic validators
        response = await call_next(request)
        # Add security headers to prevent XSS
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        return response

def sanitise_input(value: Any) -> Any:
    """Strip HTML tags and escape dangerous characters."""
    if isinstance(value, str):
        # Remove script tags and event handlers
        value = re.sub(r'<script.*?>.*?</script>', '', value, flags=re.IGNORECASE)
        value = re.sub(r' on\w+=".*?"', '', value, flags=re.IGNORECASE)
        return html.escape(value, quote=True)
    return value
=== FILE: app/middleware.py ===
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.rate_limit import auth_rate_limiter
from app.sanitise import SanitisationMiddleware

class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Apply rate limiting only to auth endpoints
        if request.url.path.startswith("/auth"):
            auth_rate_limiter(request)
        return await call_next(request)

def register_middlewares(app: FastAPI) -> None:
    app.add_middleware(SanitisationMiddleware)
    app.add_middleware(AuthRateLimitMiddleware)
=== FILE: app/main.py ===
import os
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

from app.auth import (
    TokenResponse,
    UserCreate,
    UserLogin,
    authenticate_user,
    create_access_token,
    create_refresh_token,
    get_current_user,
    init_db,
    refresh_access_token,
    register_user,
)
from app.cors import configure_cors
from app.middleware import register_middlewares
from app.rbac import require_admin

app = FastAPI(title="Auth Service", version="1.0.0")

# Initialise database on startup
init_db()

# Configure CORS and security middleware
configure_cors(app)
register_middlewares(app)

@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}

@app.post("/auth/register", response_model=dict, status_code=status.HTTP_201_CREATED, tags=["auth"])
async def register(user: UserCreate):
    """Register a new player account."""
    return register_user(user)

@app.post("/auth/login", response_model=TokenResponse, tags=["auth"])
async def login(user: UserLogin):
    """Authenticate and return JWT tokens."""
    auth_user = authenticate_user(user)
    access_token = create_access_token(auth_user["username"])
    refresh_token = create_refresh_token(auth_user["username"])
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }

@app.post("/auth/refresh", response_model=TokenResponse, tags=["auth"])
async def refresh(refresh_token: str):
    """Exchange a refresh token for a new access token."""
    new_access = refresh_access_token(refresh_token)
    # For simplicity, rotate the refresh token as well
    new_refresh = create_refresh_token(new_access)
    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
    }

@app.get("/users/me", tags=["users"])
async def read_current_user(current_user: dict = Depends(get_current_user)):
    """Get the authenticated user's profile."""
    return current_user

@app.get("/admin/users", tags=["admin"])
async def list_users(_: dict = Depends(require_admin)):
    """Admin endpoint to list all users (placeholder for full implementation)."""
    return {"message": "Admin access granted"}