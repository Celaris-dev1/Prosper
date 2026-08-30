from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app import models, schemas, auth
from app.database import get_db, init_db
from app.config import settings
from jose import JWTError

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Auth Server", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/auth/register", response_model=schemas.TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_register)
def register(user_data: schemas.UserCreate, request: Request, db: Session = Depends(get_db)):
    """
    Register a new user.
    Returns access and refresh tokens immediately.
    """
    # Check if user already exists
    existing_user = db.query(models.User).filter(models.User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )
    # Hash password
    hashed = auth.get_password_hash(user_data.password)
    user = models.User(email=user_data.email, hashed_password=hashed)
    db.add(user)
    db.commit()
    db.refresh(user)

    # Create tokens
    access_token, _, _ = auth.create_access_token(user.id)
    refresh_token, refresh_jti, refresh_exp = auth.create_refresh_token(user.id)
    # We don't need to store refresh token JTI in blacklist until logout, but we could store it for tracking.

    return schemas.TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )

@app.post("/auth/login", response_model=schemas.TokenResponse)
@limiter.limit(settings.rate_limit_login)
def login(user_data: schemas.UserLogin, request: Request, db: Session = Depends(get_db)):
    """
    Authenticate user and return tokens.
    """
    user = db.query(models.User).filter(models.User.email == user_data.email).first()
    if not user or not auth.verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    access_token, _, _ = auth.create_access_token(user.id)
    refresh_token, _, _ = auth.create_refresh_token(user.id)
    return schemas.TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )

@app.post("/auth/refresh", response_model=schemas.TokenResponse)
@limiter.limit(settings.rate_limit_refresh)
def refresh_token(refresh_data: schemas.RefreshRequest, request: Request, db: Session = Depends(get_db)):
    """
    Exchange a valid refresh token for a new access token (and a new refresh token).
    """
    try:
        payload = auth.decode_token(refresh_data.refresh_token, expected_type="refresh")
        jti = payload.get("jti")
        if auth.is_token_blacklisted(db, jti):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked")
        user_id = int(payload.get("sub"))
        user = db.query(models.User).filter(models.User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        # Blacklist the old refresh token to prevent reuse (optional but recommended)
        auth.blacklist_token(db, jti, user_id, datetime.fromtimestamp(payload["exp"]))
        # Create new tokens
        access_token, _, _ = auth.create_access_token(user.id)
        new_refresh_token, _, _ = auth.create_refresh_token(user.id)
        return schemas.TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token
        )
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.rate_limit_logout)
def logout(logout_data: schemas.LogoutRequest, request: Request, db: Session = Depends(get_db)):
    """
    Revoke a refresh token by adding its JTI to the blacklist.
    Access tokens are short-lived and typically not blacklisted, but could be added similarly.
    """
    try:
        payload = auth.decode_token(logout_data.refresh_token, expected_type="refresh")
        jti = payload.get("jti")
        user_id = int(payload.get("sub"))
        expires_at = datetime.fromtimestamp(payload["exp"])
        auth.blacklist_token(db, jti, user_id, expires_at)
        return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

# Example protected endpoint to demonstrate dependency
@app.get("/auth/me", response_model=schemas.UserOut)
def read_users_me(current_user: models.User = Depends(get_current_user)):
    return current_user