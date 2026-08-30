"""
Unit tests for the design subagent engine.
"""

import pytest
from design_subagent import (
    get_color_palette,
    get_hud_layout,
    get_typography,
    get_asset_prompts,
    DesignSubagentError,
)


def test_get_color_palette_valid():
    palette = get_color_palette("space")
    assert palette["primary"] == "#0B1026"
    assert palette["accent"] == "#00E5FF"


def test_get_hud_layout_valid():
    hud = get_hud_layout("space")
    assert "top_bar" in hud
    assert "bottom_bar" in hud


def test_get_typography_valid():
    typo = get_typography("space")
    assert "Orbitron" in typo["font_family"]
    assert typo["base_size"] == 16


def test_get_asset_prompts_valid():
    prompts = get_asset_prompts("space")
    assert len(prompts) > 0
    assert all(isinstance(p, str) for p in prompts)


def test_invalid_genre():
    with pytest.raises(DesignSubagentError):
        get_color_palette("fantasy")


def test_empty_genre():
    with pytest.raises(DesignSubagentError):
        get_hud_layout("")


def test_non_string_genre():
    with pytest.raises(DesignSubagentError):
        get_typography(123)