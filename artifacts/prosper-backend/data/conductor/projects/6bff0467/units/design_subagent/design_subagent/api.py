from fastapi import FastAPI, HTTPException, Query
from .models import DesignSpec
from .services import DesignService

app = FastAPI(title="Design Subagent API", version="1.0.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/design", response_model=DesignSpec)
def get_design(genre: str = Query(..., description="Game genre")):
    try:
        return DesignService.get_design_spec(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))