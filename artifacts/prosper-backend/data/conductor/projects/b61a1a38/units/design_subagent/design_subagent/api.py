from fastapi import FastAPI, HTTPException
from .models import (
    Genre, ColorPalette, Typography, HUDLayout, DesignElements,
    AssetPrompt, AssetPrompts, DesignSpec, DesignRequest
)
from .services import (
    get_palette, get_hud_layout, get_typography,
    get_asset_prompts, get_design_spec, DesignGeneratorService
)

app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "Design Subagent API"}

@app.post("/design", response_model=DesignSpec)
def create_design(request: DesignRequest):
    try:
        return get_design_spec(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/palette/{genre}", response_model=ColorPalette)
def palette(genre: Genre):
    return get_palette(genre)

@app.get("/hud/{genre}", response_model=HUDLayout)
def hud(genre: Genre):
    return get_hud_layout(genre)

@app.get("/typography/{genre}", response_model=Typography)
def typography(genre: Genre):
    return get_typography(genre)

@app.get("/asset_prompts/{genre}", response_model=AssetPrompts)
def asset_prompts(genre: Genre):
    return get_asset_prompts(genre)