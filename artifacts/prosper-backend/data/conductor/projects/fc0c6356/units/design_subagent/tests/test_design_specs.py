"""
Tests for the design_subagent package.
"""

import pytest

from design_subagent import DesignSpec, PALETTE, HUD_LAYOUT, TYPOGRAPHY, ASSET_PROMPTS


def test_palette_has_required_keys():
    """Ensure all required palette colors are present and non-empty."""
    spec = DesignSpec()
    spec.validate()  # raises if invalid


def test_hud_layout_has_required_keys():
    """Ensure all HUD elements have x, y, width, height."""
    spec = DesignSpec()
    spec.validate()


def test_typography_has_required_keys():
    """Ensure typography settings are present."""
    spec = DesignSpec()
    spec.validate()


def test_asset_prompts_categories():
    """Ensure asset prompts contain all expected categories and entries."""
    assert "turrets" in ASSET_PROMPTS
    assert "enemies" in ASSET_PROMPTS
    assert "environment" in ASSET_PROMPTS

    # Check each category has at least one prompt
    for category in ASSET_PROMPTS.values():
        assert len(category) > 0


def test_asset_prompts_non_empty():
    """Ensure every prompt string is non-empty."""
    for category in ASSET_PROMPTS.values():
        for prompt in category.values():
            assert prompt.strip() != ""


def test_design_spec_to_dict():
    """Ensure to_dict returns the expected structure."""
    spec = DesignSpec()
    data = spec.to_dict()
    assert "palette" in data
    assert "hud_layout" in data
    assert "typography" in data
    assert data["palette"] == PALETTE
    assert data["hud_layout"] == HUD_LAYOUT
    assert data["typography"] == TYPOGRAPHY