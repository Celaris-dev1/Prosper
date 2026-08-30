from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from .routers import chat
from .database import Base, engine
from .services.rate_limit import limiter

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Chat System")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)

def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})

app.include_router(chat.router)