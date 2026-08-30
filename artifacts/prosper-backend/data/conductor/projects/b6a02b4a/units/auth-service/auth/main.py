import os
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
import jwt
from jwt import PyJWTError
from passlib.context import CryptContext
from .middleware import SecurityHeadersMiddleware, InputSanitizationMiddleware
from .rate_limit import RateLimiter, rate_limit_dependency
from .rbac import get_current_user, require_role
from .sanitize import sanitize_string

# Load security schema (contracts unit)
import json
import pathlib

CONTRACTS_DIR = os.getenv("CONTRACTS_DIR", str(pathlib.Path(__file__).parent.parent / "contracts"))
SECURITY_SCHEMA_PATH = os.path.join(CONTRACTS_DIR, "security.schema.json")

def load_security_schema():
    with open(SECURITY_SCHEMA_PATH) as f:
        return json.load(f)

security_schema = load_security_schema()

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET environment variable must be set")

JWT_ALGORITHM = security_schema.get("jwt", {}).get("algorithm", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = security_schema.get("jwt", {}).get("access_token_expire_minutes", 15)
REFRESH_TOKEN_EXPIRE_DAYS = security_schema.get("jwt", {}).get("refresh_token_expire_days", 7)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# In-memory user store – in production replace with DB
# This is a placeholder; real users would come from the game DB.
USERS = {
    "player": {
        "username": "player",
        "hashed_password": pwd_context.hash("playerpass"),
        "role": "player",
        "disabled": False
    },
    "admin": {
        "username": "admin",
        "hashed_password": pwd_context.hash("adminpass"),
        "role": "admin",
        "disabled": False
    }
}

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    refresh_token: str

class User(BaseModel):
    username: str
    role: str
    disabled: bool = False

# Rate limiter instance (shared)
rate_limiter = RateLimiter(
    max_requests=security_schema.get("rate_limits", {}).get("auth", {}).get("max_requests", 5),
    window_seconds=security_schema.get("rate_limits", {}).get("auth", {}).get("window_seconds", 60)
)

app = FastAPI(title="Auth Service", version="1.0.0")

# CORS configuration
cors_origins = security_schema.get("cors", {}).get("allowed_origins", ["http://localhost:3000"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"]
)

# Security headers & input sanitisation middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(InputSanitizationMiddleware)

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def authenticate_user(username: str, password: str):
    user = USERS.get(username)
    if not user or user["disabled"]:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

@app.post("/auth/login", response_model=Token, dependencies=[Depends(rate_limit_dependency)])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(sanitize_string(form_data.username), form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token({"sub": user["username"], "role": user["role"]})
    refresh_token = create_refresh_token({"sub": user["username"]})
    return Token(access_token=access_token, refresh_token=refresh_token)

@app.post("/auth/refresh", response_model=Token, dependencies=[Depends(rate_limit_dependency)])
async def refresh_token(refresh_request: RefreshRequest):
    try:
        payload = jwt.decode(refresh_request.refresh_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        username = payload.get("sub")
        user = USERS.get(username)
        if not user or user["disabled"]:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        access_token = create_access_token({"sub": user["username"], "role": user["role"]})
        new_refresh = create_refresh_token({"sub": user["username"]})
        return Token(access_token=access_token, refresh_token=new_refresh)
    except PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(current_user: User = Depends(get_current_user)):
    # In a stateless JWT setup, logout is client-side. This endpoint exists for completeness.
    return None

@app.get("/auth/me", response_model=User)
async def read_me(current_user: User = Depends(get_current_user)):
    return current_user

@app.get("/auth/health")
async def health():
    return {"status": "ok"}