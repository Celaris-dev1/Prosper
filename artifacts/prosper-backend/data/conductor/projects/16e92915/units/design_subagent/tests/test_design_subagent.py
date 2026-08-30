"""Tests for the Design Subagent service."""

import pytest

from design_subagent import (
    AssetPrompt,
    ColorPalette,
    DesignService,
    DesignSpec,
    HudLayout,
    Typography,
)


@pytest.fixture
def service() -> DesignService:
    return DesignService()


def test_get_palette_returns_color_palette(service: DesignService) -> None:
    palette = service.get_palette("snake")
    assert isinstance(palette, ColorPalette)
    assert palette.background == "#0d1117"
    assert palette.primary == "#00ff00"


def test_get_hud_layout_returns_hud_layout(service: DesignService) -> None:
    hud = service.get_hud_layout("arcade")
    assert isinstance(hud, HudLayout)
    assert hud.score_position == (20, 20)
    assert hud.font_size == 24


def test_get_typography_returns_typography(service: DesignService) -> None:
    typography = service.get_typography("retro")
    assert isinstance(typography, Typography)
    assert "VT323" in typography.font_family


def test_get_asset_prompts_returns_asset_prompt(service: DesignService) -> None:
    prompts = service.get_asset_prompts("neon")
    assert isinstance(prompts, AssetPrompt)
    assert "neon" in prompts.sprite.lower()


def test_get_design_spec_returns_complete_spec(service: DesignService) -> None:
    spec = service.get_design_spec("classic")
    assert isinstance(spec, DesignSpec)
    assert spec.genre == "classic"
    assert isinstance(spec.palette, ColorPalette)
    assert isinstance(spec.hud, HudLayout)
    assert isinstance(spec.typography, Typography)
    assert isinstance(spec.asset_prompts, AssetPrompt)


def test_invalid_genre_raises_value_error(service: DesignService) -> None:
    with pytest.raises(ValueError):
        service.get_design_spec("unknown")


def test_empty_genre_raises_value_error(service: DesignService) -> None:
    with pytest.raises(ValueError):
        service.get_design_spec("")