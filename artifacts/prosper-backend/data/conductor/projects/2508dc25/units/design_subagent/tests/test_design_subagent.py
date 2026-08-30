import pytest
from design_subagent import get_design_spec, list_genres, get_design_spec_for_game, DesignSpec

def test_get_design_spec_known_genre():
    spec = get_design_spec("space")
    assert isinstance(spec, DesignSpec)
    assert spec.color_palette["background"] == "#0b0c10"

def test_get_design_spec_case_insensitive():
    spec = get_design_spec("SPACE")
    assert spec.color_palette["primary"] == "#45a29e"

def test_get_design_spec_unknown_genre():
    with pytest.raises(ValueError):
        get_design_spec("unknown")

def test_get_design_spec_default():
    spec = get_design_spec()
    assert spec.color_palette["background"] == "#0b0c10"  # default is space

def test_list_genres():
    genres = list_genres()
    assert "space" in genres
    assert "cyberpunk" in genres
    assert "fantasy" in genres

def test_service_function():
    spec = get_design_spec_for_game("cyberpunk")
    assert spec.typography["font_family"] == "Rajdhani, sans-serif"

def test_service_available_genres():
    genres = get_available_genres()
    assert len(genres) == 3