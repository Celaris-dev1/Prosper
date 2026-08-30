import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Set, Tuple

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field, validator

# Load environment variables
load_dotenv()

# ---------- Configuration ----------
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY environment variable not set")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))

# ---------- In-memory stores (replace with DB/Redis in production) ----------
# user_id -> {username, email, password_hash}
users: Dict[str, dict] = {}
# username/email -> user_id
user_index: Dict[str, str] = {}
# jti -> expiry timestamp
blacklist: Set[Tuple[str, float]] = set()
# IP -> list of (timestamp) for rate limiting
request_log: Dict[str, list] = {}

# ---------- Schemas ----------
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, regex="^[a-zA-Z0-9_]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)

    @validator("password")
    def password_strength(cls, v):
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v

class LoginRequest(BaseModel):
    username_or_email: str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class LogoutRequest(BaseModel):
    access_token: str

# ---------- JWT Utilities ----------
def create_token(user_id: str, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str, expected_type: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    if payload.get("type") != expected_type:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
    jti = payload.get("jti")
    if not jti:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing JTI")
    # Check blacklist
    now = time.time()
    for stored_jti, expiry in blacklist:
        if stored_jti == jti:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")
        if expiry < now:
            blacklist.discard((stored_jti, expiry))
    return payload

def get_user_id_from_token(token: str, expected_type: str) -> str:
    payload = decode_token(token, expected_type)
    return payload["sub"]

# ---------- Rate Limiting ----------
def rate_limit(request: Request) -> None:
    client_ip = request.client.host
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW
    # Clean old entries
    request_log[client_ip] = [t for t in request_log.get(client_ip, []) if t > window_start]
    if len(request_log[client_ip]) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again later."
        )
    request_log[client_ip].append(now)

# ---------- Password Hashing ----------
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

# ---------- FastAPI App ----------
app = FastAPI(title="Auth Server", version="1.0.0")

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    # Apply rate limiting to /auth endpoints
    if request.url.path.startswith("/auth/"):
        try:
            rate_limit(request)
        except HTTPException as e:
            return JSONResponse(status_code=e.status_code, content={"detail": e.detail})
    response = await call_next(request)
    return response

@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest):
    # Check uniqueness
    if req.username in user_index or req.email in user_index:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email already exists")
    user_id = str(uuid.uuid4())
    password_hash = hash_password(req.password)
    users[user_id] = {
        "username": req.username,
        "email": req.email,
        "password_hash": password_hash,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    user_index[req.username] = user_id
    user_index[req.email] = user_id
    return {"message": "User registered successfully", "user_id": user_id}

@app.post("/auth/login")
async def login(req: LoginRequest):
    # Find user by username or email
    user_id = user_index.get(req.username_or_email)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    user = users[user_id]
    if not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    access_token = create_token(user_id, "access", timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    refresh_token = create_token(user_id, "refresh", timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@app.post("/auth/refresh")
async def refresh(req: RefreshRequest):
    payload = decode_token(req.refresh_token, "refresh")
    user_id = payload["sub"]
    # Optionally check if user still exists
    if user_id not in users:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    new_access_token = create_token(user_id, "access", timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return {"access_token": new_access_token, "token_type": "bearer", "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60}

@app.post("/auth/logout", status_code=status.HTTP_200_OK)
async def logout(req: LogoutRequest):
    payload = decode_token(req.access_token, "access")
    jti = payload["jti"]
    exp = payload["exp"]
    blacklist.add((jti, exp))
    return {"message": "Successfully logged out"}

@app.get("/auth/protected")
async def protected(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid Authorization header")
    token = auth_header.split(" ")[1]
    user_id = get_user_id_from_token(token, "access")
    user = users.get(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return {"message": "You have access", "user_id": user_id, "username": user["username"]}

# Root health check
@app.get("/health")
async def health():
    return {"status": "ok"}