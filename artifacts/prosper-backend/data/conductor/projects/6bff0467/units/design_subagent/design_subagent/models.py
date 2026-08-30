from pydantic import BaseModel

class ColorPalette(BaseModel):
    primary: str
    secondary: str
    accent: str
    background: str
    text: str

class HUDLayout(BaseModel):
    health_bar_position: str
    score_position: str
    ammo_position: str
    minimap_position: str

class Typography(BaseModel):
    font_family: str
    font_size: int
    heading_size: int

class AssetPrompt(BaseModel):
    ship_prompt: str
    enemy_prompt: str
    asteroid_prompt: str
    background_prompt: str

class DesignSpec(BaseModel):
    genre: str
    palette: ColorPalette
    hud: HUDLayout
    typography: Typography
    asset_prompts: AssetPrompt