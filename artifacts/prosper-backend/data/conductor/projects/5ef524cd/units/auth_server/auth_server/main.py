from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from slowapi.errors import RateLimitExceeded
from slowapi import Limiter, _rate_limit_exceeded_handler
from . import models, schemas, security
from .database import engine, get_db

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Auth Server", version="1.0.0")

# Rate limiting setup
app.state.limiter = security.limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded. Please try again later."}
    )

@app.post("/auth/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
@security.limiter.limit("5/minute")
def register(user_data: schemas.UserCreate, db: Session = Depends(get_db)):
    # Check existing username/email
    if db.query(models.User).filter(models.User.username == user_data.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    if db.query(models.User).filter(models.User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed = security.hash_password(user_data.password)
    user = models.User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/auth/login", response_model=schemas.TokenResponse)
@security.limiter.limit("5/minute")
def login(login_data: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == login_data.username).first()
    if not user or not security.verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")

    access_token = security.create_access_token(user.username)
    refresh_token = security.create_refresh_token(user.username)
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

@app.post("/auth/refresh", response_model=schemas.TokenResponse)
@security.limiter.limit("10/minute")
def refresh(refresh_data: schemas.RefreshRequest, db: Session = Depends(get_db)):
    payload = security.decode_token(refresh_data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    jti = payload.get("jti")
    if not jti or security.is_token_blacklisted(jti, db):
        raise HTTPException(status_code=401, detail="Refresh token revoked")

    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Invalid refresh token payload")
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    # Blacklist the old refresh token (optional but good practice)
    security.blacklist_token(refresh_data.refresh_token, db)

    access_token = security.create_access_token(user.username)
    new_refresh_token = security.create_refresh_token(user.username)
    return {"access_token": access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}

@app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
@security.limiter.limit("5/minute")
def logout(request: Request, db: Session = Depends(get_db)):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")
    token = auth_header.split(" ")[1]
    if not security.blacklist_token(token, db):
        raise HTTPException(status_code=400, detail="Invalid token")
    return None