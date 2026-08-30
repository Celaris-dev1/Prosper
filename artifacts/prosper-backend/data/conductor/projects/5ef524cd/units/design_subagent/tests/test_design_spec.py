"""Tests for the design_subagent package."""

import pytest

from design_subagent.design_spec import (
    DesignSpec,
    get_design_spec,
    get_color_palette,
    get_typography,
    get_hud_layout,
    generate_asset_prompt,
    ALLOWED_SHIP_TYPES,
    ALLOWED_FACTIONS,
    ALLOWED_ENVIRONMENTS,
)


@pytest.fixture
def spec() -> DesignSpec:
    return DesignSpec()


def test_get_palette_all(spec: DesignSpec):
    palettes = spec.get_palette()
    assert set(palettes.keys()) == set(ALLOWED_FACTIONS)
    for faction, colors in palettes.items():
        assert "primary" in colors
        assert "secondary" in colors
        assert "accent" in colors
        assert "background" in colors
        assert "text" in colors


def test_get_palette_specific(spec: DesignSpec):
    palette = spec.get_palette("terran")
    assert palette["primary"] == (0, 102, 204)


def test_get_palette_invalid(spec: DesignSpec):
    with pytest.raises(ValueError):
        spec.get_palette("unknown")


def test_get_typography(spec: DesignSpec):
    typography = spec.get_typography()
    assert "font_family" in typography
    assert "font_sizes" in typography
    assert "font_weights" in typography
    assert typography["font_sizes"]["h1"] == 48


def test_get_hud_layout(spec: DesignSpec):
    layout = spec.get_hud_layout()
    assert "health_bar" in layout
    assert "minimap" in layout
    assert "chat" in layout


def test_generate_asset_prompt_valid(spec: DesignSpec):
    prompt = spec.generate_asset_prompt("fighter", "terran", "nebula")
    assert "fighter" in prompt
    assert "terran" in prompt
    assert "nebula" in prompt
    assert "RGB" in prompt


def test_generate_asset_prompt_no_environment(spec: DesignSpec):
    prompt = spec.generate_asset_prompt("freighter", "cryonid")
    assert "deep space" in prompt


def test_generate_asset_prompt_invalid_ship(spec: DesignSpec):
    with pytest.raises(ValueError):
        spec.generate_asset_prompt("invalid", "terran")


def test_generate_asset_prompt_invalid_faction(spec: DesignSpec):
    with pytest.raises(ValueError):
        spec.generate_asset_prompt("fighter", "invalid")


def test_generate_asset_prompt_invalid_environment(spec: DesignSpec):
    with pytest.raises(ValueError):
        spec.generate_asset_prompt("fighter", "terran", "invalid")


def test_module_level_functions():
    assert get_design_spec()["faction_palettes"] == get_color_palette()
    assert get_typography()["font_family"] == "Orbitron, sans-serif"
    assert "health_bar" in get_hud_layout()
    prompt = generate_asset_prompt("scout", "voidborn", "asteroid_field")
    assert "scout" in prompt
    assert "voidborn" in prompt
    assert "asteroid_field" in prompt