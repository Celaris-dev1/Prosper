from fastapi import FastAPI
from .routes import router
from .database import init_db

app = FastAPI(title="Score Service", version="1.0.0")

# Initialize database tables
@app.on_event("startup")
def on_startup():
    init_db()

# Include score routes
app.include_router(router)

# Health check endpoint (not part of OpenAPI spec but useful for orchestration)
@app.get("/health")
async def health():
    return {"status": "ok"}