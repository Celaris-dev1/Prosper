from fastapi import FastAPI, HTTPException, Path
from .models import Genre, DesignSpec
from .services import get_design_spec

app = FastAPI(title="Design Subagent API", version="1.0.0")

@app.get("/design/{genre}", response_model=DesignSpec)
async def get_design(genre: Genre = Path(..., description="Game genre")):
    try:
        return get_design_spec(genre)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))