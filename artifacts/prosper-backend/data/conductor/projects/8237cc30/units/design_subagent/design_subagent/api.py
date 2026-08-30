from fastapi import FastAPI, HTTPException, Query
from typing import Optional
from .models import DesignSpec
from .services import get_design_spec, get_all_genres, generate_asset_prompt

app = FastAPI(title="Design Subagent API", version="1.0.0")

@app.get("/design/spec", response_model=DesignSpec)
def get_spec(genre: str = Query(..., description="Game genre")):
    spec = get_design_spec(genre)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Genre '{genre}' not supported")
    return spec

@app.get("/design/palette")
def get_palette(genre: str = Query(..., description="Game genre")):
    spec = get_design_spec(genre)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Genre '{genre}' not supported")
    return spec.palette

@app.get("/design/hud")
def get_hud(genre: str = Query(..., description="Game genre")):
    spec = get_design_spec(genre)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Genre '{genre}' not supported")
    return spec.hud

@app.get("/design/typography")
def get_typography(genre: str = Query(..., description="Game genre")):
    spec = get_design_spec(genre)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Genre '{genre}' not supported")
    return spec.typography

@app.get("/design/asset-prompt")
def get_asset_prompt(
    genre: str = Query(..., description="Game genre"),
    asset_type: str = Query(..., description="Asset type: character, environment, ui, effects")
):
    prompt = generate_asset_prompt(genre, asset_type)
    if not prompt:
        raise HTTPException(status_code=404, detail=f"Asset prompt not found for genre '{genre}' and type '{asset_type}'")
    return {"prompt": prompt}

@app.get("/design/genres")
def list_genres():
    return {"genres": get_all_genres()}