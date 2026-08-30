from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .api import router
from .models import Base

# In production, this would come from configuration and use a real DB.
DATABASE_URL = "sqlite:///./faction_system.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override the placeholder dependency in api.py
from .api import get_db as api_get_db

api_get_db.__globals__["get_db"] = get_db

app = FastAPI(title="Celaris Faction System", version="0.1.0")
app.include_router(router)