from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from .models import Level, LevelTransition, ProgressUpdate
from .level_manager import LevelManager

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Level System API", version="0.1.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

manager = LevelManager()

@app.get("/health")
@limiter.limit("10/minute")
async def health(request: Request):
    return {"status": "ok"}

@app.get("/levels", response_model=list[Level])
@limiter.limit("30/minute")
async def list_levels(request: Request):
    return manager.list_levels()

@app.get("/levels/{level_id}", response_model=Level)
@limiter.limit("30/minute")
async def get_level(level_id: str, request: Request):
    level = manager.get_level(level_id)
    if not level:
        raise HTTPException(status_code=404, detail="Level not found")
    return level

@app.get("/levels/{level_id}/transitions", response_model=list[LevelTransition])
@limiter.limit("30/minute")
async def get_transitions(level_id: str, request: Request):
    transitions = manager.get_transitions(level_id)
    if not transitions:
        raise HTTPException(status_code=404, detail="No transitions found")
    return transitions

@app.post("/progress", status_code=201)
@limiter.limit("20/minute")
async def update_progress(update: ProgressUpdate, request: Request):
    success = manager.update_progress(update)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid progress update")
    return {"status": "updated"}

@app.get("/progress/{level_id}")
@limiter.limit("30/minute")
async def get_progress(level_id: str, request: Request):
    progress = manager.get_progress(level_id)
    if progress is None:
        raise HTTPException(status_code=404, detail="No progress for this level")
    return progress

@app.get("/transition/{from_level}/{to_level}")
@limiter.limit("30/minute")
async def check_transition(from_level: str, to_level: str, request: Request):
    allowed = manager.can_transition(from_level, to_level)
    return {"allowed": allowed}