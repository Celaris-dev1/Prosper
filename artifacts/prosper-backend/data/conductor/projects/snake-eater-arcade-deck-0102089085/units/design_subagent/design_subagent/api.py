from fastapi import FastAPI, HTTPException, Query
from .models import DesignSpec
from .services import get_design_spec

app = FastAPI(title="Design Subagent", version="1.0.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/design/{genre}", response_model=DesignSpec)
def design(genre: str = Query(..., min_length=1, max_length=20, pattern="^[a-zA-Z0-9]+$")):
    try:
        return get_design_spec(genre)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))