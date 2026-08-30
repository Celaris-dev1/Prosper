from design_subagent.services import generate_asset_prompts
from design_subagent.models import ColorPalette, HUDLayout, Typography

def test_generate_asset_prompts_retro():
    result = generate_asset_prompts("retro")
    assert isinstance(result["color_palette"], dict)
    assert result["color_palette"]["name"] == "Retro"
    assert len(result["asset_prompts"]) > 0

def test_generate_asset_prompts_futuristic():
    result = generate_asset_prompts("futuristic")
    assert isinstance(result["hud_layout"], dict)
    assert result["hud_layout"]["layout_name"] == "Modern"
    assert len(result["asset_prompts"]) > 0

def test_generate_asset_prompts_invalid_genre():
    try:
        generate_asset_prompts("unknown")
        assert False, "Expected ValueError for unknown genre"
    except ValueError as e:
        assert str(e) == "Unsupported game genre for asset prompts"

# Run tests (for demonstration; in practice, use a test runner)
test_generate_asset_prompts_retro()
test_generate_asset_prompts_futuristic()
test_generate_asset_prompts_invalid_genre()