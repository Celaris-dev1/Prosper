import jwt
from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db

def get_current_user(authorization: str = Header(...), db: Session = Depends(get_db)) -> int:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = authorization.split(" ")[1]
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        player_id = payload.get("sub")
        if player_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return int(player_id)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")