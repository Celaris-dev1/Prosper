from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from .models import DesignSpec
from .design_specs import get_design_spec, DESIGN_SPECS
import time
from collections import defaultdict

app = FastAPI(title="Design Subagent", version="1.0.0")

# Simple rate limiting: 100 requests per minute per IP
RATE_LIMIT = 100
WINDOW_SECONDS = 60
request_log = defaultdict(list)

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host
    now = time.time()
    # Remove old timestamps
    request_log[client_ip] = [t for t in request_log[client_ip] if now - t < WINDOW_SECONDS]
    if len(request_log[client_ip]) >= RATE_LIMIT:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    request_log[client_ip].append(now)
    response = await call_next(request)
    return response

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/design/{genre}", response_model=DesignSpec)
async def get_design(genre: str):
    spec = get_design_spec(genre)
    if spec is None:
        raise HTTPException(status_code=404, detail=f"Genre '{genre}' not found")
    return spec

@app.get("/genres")
async def list_genres():
    return {"genres": list(DESIGN_SPECS.keys())}