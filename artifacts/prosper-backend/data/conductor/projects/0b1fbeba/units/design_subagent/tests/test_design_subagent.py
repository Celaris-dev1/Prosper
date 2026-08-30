"""Tests for the DesignService."""

import pytest

from design_subagent import DesignService, DesignSpec


@pytest.fixture
def service() -> DesignService:
    return DesignService()


def test_get_design_spec_returns_valid_spec(service: DesignService) -> None:
    spec = service.get_design_spec("snake")
    assert isinstance(spec, DesignSpec)
    assert spec.genre == "snake"
    assert spec.palette.primary == "#00E676"
    assert spec.hud.score_position == "top-left"
    assert spec.typography.font_family == "'Press Start 2P', monospace"
    assert len(spec.asset_prompts) == 4


def test_get_design_spec_fallback_for_unknown_genre(service: DesignService) -> None:
    spec = service.get_design_spec("unknown")
    assert spec.genre == "default"
    assert spec.palette.primary == "#4CAF50"


def test_get_design_spec_case_insensitive(service: DesignService) -> None:
    spec = service.get_design_spec("SNAKE")
    assert spec.genre == "snake"


def test_get_design_spec_invalid_genre_raises(service: DesignService) -> None:
    with pytest.raises(ValueError):
        service.get_design_spec("")
    with pytest.raises(ValueError):
        service.get_design_spec("   ")
    with pytest.raises(ValueError):
        service.get_design_spec(123)  # type: ignore[arg-type]


def test_component_getters(service: DesignService) -> None:
    palette = service.get_color_palette("arcade")
    assert palette.accent == "#00E5FF"
    hud = service.get_hud_layout("arcade")
    assert hud.timer_position == "top-center"
    typography = service.get_typography("arcade")
    assert typography.title_size == 52
    prompts = service.get_asset_prompts("arcade")
    assert len(prompts) == 4