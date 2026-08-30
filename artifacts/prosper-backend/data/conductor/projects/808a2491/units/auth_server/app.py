from fastapi import FastAPI
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from database import engine, Base
from models import User  # noqa: F401
from routes import router
from security import limiter

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Auth Server", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.include_router(router, prefix="/auth", tags=["auth"])

@app.get("/health")
def health():
    return {"status": "ok"}