"""
Unit tests for the Design Subagent service.
"""

import pytest
from design_subagent import (
    generate_color_palette,
    generate_hud_layout,
    generate_typography,
    generate_asset_prompts,
    generate_full_design_spec,
    _validate_genre
)

def test_validate_genre_valid():
    assert _validate_genre("Platformer") == "platformer"
    assert _validate_genre("  RPG  ") == "rpg"

def test_validate_genre_invalid():
    with pytest.raises(ValueError):
        _validate_genre("")
    with pytest.raises(ValueError):
        _validate_genre(123)
    with pytest.raises(ValueError):
        _validate_genre("unknown")

def test_color_palette_platformer():
    palette = generate_color_palette("platformer")
    assert "primary" in palette
    assert len(palette["primary"]) == 3
    assert palette["primary"][0].startswith("#")

def test_color_palette_all_genres():
    for genre in ["platformer", "shooter", "rpg", "puzzle", "racing"]:
        palette = generate_color_palette(genre)
        assert all(key in palette for key in ["primary", "secondary", "accent", "background", "ui"])

def test_hud_layout_platformer():
    layout = generate_hud_layout("platformer")
    assert "coin_counter" in layout
    assert "minimap" not in layout

def test_hud_layout_shooter():
    layout = generate_hud_layout("shooter")
    assert "ammo_counter" in layout
    assert "crosshair" in layout

def test_typography_defaults():
    typo = generate_typography("rpg")
    assert typo["font_family"] == "Georgia, serif"
    assert typo["title_size"] == 44

def test_typography_all_genres():
    for genre in ["platformer", "shooter", "rpg", "puzzle", "racing"]:
        typo = generate_typography(genre)
        assert typo["title_size"] > 0
        assert typo["body_size"] > 0

def test_asset_prompts_platformer():
    prompts = generate_asset_prompts("platformer")
    assert any("coin" in p.lower() for p in prompts)
    assert len(prompts) >= 5

def test_full_design_spec():
    spec = generate_full_design_spec("platformer")
    assert spec["genre"] == "platformer"
    assert "color_palette" in spec
    assert "hud_layout" in spec
    assert "typography" in spec
    assert "asset_prompts" in spec

def test_invalid_genre_raises():
    with pytest.raises(ValueError):
        generate_full_design_spec("invalid")