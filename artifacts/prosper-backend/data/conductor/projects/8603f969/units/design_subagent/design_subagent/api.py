from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from .services import generate_design_spec, list_genres
from .models import DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompt

app = FastAPI(title="Design Subagent", version="1.0.0")

# Pydantic models for API responses
class ColorPaletteOut(BaseModel):
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    fruit_colors: List[str]
    bomb_color: str
    basket_color: str

class HUDLayoutOut(BaseModel):
    score_position: str
    lives_position: str
    timer_position: str
    font_size: int
    padding: int

class TypographyOut(BaseModel):
    font_family: str
    title_size: int
    body_size: int
    color: str

class AssetPromptOut(BaseModel):
    fruit: str
    bomb: str
    basket: str
    background: str

class DesignSpecOut(BaseModel):
    genre: str
    palette: ColorPaletteOut
    hud: HUDLayoutOut
    typography: TypographyOut
    asset_prompts: AssetPromptOut

def to_out(spec: DesignSpec) -> DesignSpecOut:
    return DesignSpecOut(
        genre=spec.genre,
        palette=ColorPaletteOut(**spec.palette.__dict__),
        hud=HUDLayoutOut(**spec.hud.__dict__),
        typography=TypographyOut(**spec.typography.__dict__),
        asset_prompts=AssetPromptOut(**spec.asset_prompts.__dict__),
    )

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/design/{genre}", response_model=DesignSpecOut)
def get_design(genre: str):
    spec = generate_design_spec(genre)
    return to_out(spec)

@app.get("/genres", response_model=List[str])
def get_genres():
    return list_genres()