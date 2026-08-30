import pytest
from design_subagent import (
    generate_design_spec,
    generate_color_palette,
    generate_hud_layout,
    generate_typography,
    generate_asset_prompts,
)
from design_subagent.models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignSpec

def test_generate_design_spec_default():
    spec = generate_design_spec()
    assert isinstance(spec, DesignSpec)
    assert spec.genre == "space_shooter"
    assert isinstance(spec.palette, ColorPalette)
    assert isinstance(spec.hud, HUDLayout)
    assert isinstance(spec.typography, Typography)
    assert isinstance(spec.asset_prompts, AssetPrompt)

def test_generate_design_spec_custom_genre():
    spec = generate_design_spec("rpg")
    assert spec.genre == "rpg"
    assert spec.palette.primary == "#FFFFFF"

def test_generate_color_palette_space_shooter():
    palette = generate_color_palette("space_shooter")
    assert palette.primary == "#00E5FF"

def test_generate_hud_layout_space_shooter():
    hud = generate_hud_layout("space_shooter")
    assert hud.score_position == (20, 20)

def test_generate_typography_space_shooter():
    typo = generate_typography("space_shooter")
    assert typo.font_family == "Orbitron, sans-serif"

def test_generate_asset_prompts_space_shooter():
    prompts = generate_asset_prompts("space_shooter")
    assert "spaceship" in prompts.spaceship.lower()

def test_invalid_genre():
    with pytest.raises(ValueError):
        generate_design_spec("")