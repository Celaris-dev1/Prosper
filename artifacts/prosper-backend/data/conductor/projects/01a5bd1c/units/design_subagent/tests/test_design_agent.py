"""
Tests for the Design Subagent.
"""

import pytest

from design_agent import DesignAgent, get_design_spec, GENRES, DEFAULT_GENRE


def test_default_genre_is_valid():
    assert DEFAULT_GENRE in GENRES


def test_get_design_spec_returns_expected_keys():
    spec = get_design_spec("fantasy", "dragon")
    assert set(spec.keys()) == {"genre", "palette", "hud_layout", "typography", "asset_prompts"}
    assert spec["genre"] == "fantasy"
    assert isinstance(spec["palette"], list)
    assert isinstance(spec["hud_layout"], dict)
    assert isinstance(spec["typography"], dict)
    assert isinstance(spec["asset_prompts"], dict)


@pytest.mark.parametrize("genre", list(GENRES.keys()))
def test_all_genres_produce_valid_spec(genre):
    spec = get_design_spec(genre, "test theme")
    assert spec["genre"] == genre
    assert len(spec["palette"]) > 0
    assert len(spec["hud_layout"]) > 0
    assert len(spec["typography"]) > 0
    assert len(spec["asset_prompts"]) > 0


def test_invalid_genre_raises_value_error():
    with pytest.raises(ValueError):
        get_design_spec("nonexistent", "theme")


def test_empty_theme_raises_value_error():
    with pytest.raises(ValueError):
        get_design_spec("fantasy", "")


def test_agent_can_change_genre():
    agent = DesignAgent("fantasy")
    agent.set_genre("sci-fi")
    spec = agent.get_design_spec("space")
    assert spec["genre"] == "sci-fi"
    assert "space" in spec["asset_prompts"]["character"]


def test_asset_prompt_contains_theme():
    spec = get_design_spec("cyberpunk", "neon city")
    assert "neon city" in spec["asset_prompts"]["environment"]