"""
Design Subagent — Prosper 3.3
================================
A specialized LLM sub-role that runs BEFORE scaffold in the game build pipeline.
Produces a DesignSpec (palette, HUD layout, typography, UI component specs,
asset prompts) that the scaffolder consumes for visual consistency.

Also called from the web builder when a frontend/UI goal is detected.

Key capabilities:
  1. Genre-aware color palette generation
  2. Platform-aware HUD layout (Roblox vs Phaser vs Godot conventions)
  3. Typography choices tuned to genre vibe
  4. Asset prompt generation for the GameAssetPipeline
  5. Visual revision loop: takes Gemini Vision feedback → updates spec

All outputs are JSON — consumed by scaffold prompts and asset pipeline.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from core.llm import llm_call


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class ColorPalette:
    primary: str         # main brand/accent color (hex)
    secondary: str       # supporting color
    background: str      # main background
    surface: str         # panels, cards
    text: str            # primary text
    text_muted: str      # secondary text
    danger: str          # health loss, errors
    success: str         # coins, pickups, level-up
    hud_bg: str          # HUD panel background (usually semi-transparent)
    hud_text: str        # HUD text color

@dataclass
class HUDLayout:
    top_left: str        # what goes here (e.g. "health_bar", "wave_counter")
    top_right: str       # what goes here (e.g. "score", "cash")
    top_center: str      # what goes here (e.g. "level_name", "timer")
    bottom_center: str   # what goes here (e.g. "action_buttons", "jump")
    bottom_right: str    # what goes here (e.g. "minimap", "lives")
    font_size_hud: int   # px for HUD labels (typically 16-28)
    font_size_title: int # px for game-over / title screens (typically 32-64)

@dataclass
class DesignSpec:
    palette: ColorPalette
    hud: HUDLayout
    font_family: str
    font_family_mono: str
    asset_prompts: List[Dict[str, str]]   # [{name, prompt}] for sprite/asset gen
    ui_components: List[str]              # ["HealthBar", "ScoreDisplay", ...]
    vibe_notes: str                       # free-form design notes for scaffolder
    raw_llm_output: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "palette": asdict(self.palette),
            "hud": asdict(self.hud),
            "font_family": self.font_family,
            "font_family_mono": self.font_family_mono,
            "asset_prompts": self.asset_prompts,
            "ui_components": self.ui_components,
            "vibe_notes": self.vibe_notes,
        }

    def to_scaffold_context(self) -> str:
        """Return a concise string to inject into the scaffold prompt."""
        p = asdict(self.palette)
        h = asdict(self.hud)
        return (
            f"## Design Spec (use these in ALL UI/HUD code)\n\n"
            f"### Palette\n"
            + "\n".join(f"  {k}: {v}" for k, v in p.items())
            + f"\n\n### HUD Layout\n"
            + "\n".join(f"  {k}: {v}" for k, v in h.items())
            + f"\n\n### Fonts\n"
            f"  primary: {self.font_family}\n"
            f"  mono: {self.font_family_mono}\n"
            f"\n### Vibe\n{self.vibe_notes}\n"
        )


# ── Genre-seeded defaults ────────────────────────────────────────────────────

_GENRE_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "shooter": {
        "palette": ColorPalette(
            primary="#00FFFF", secondary="#FF6B00", background="#0A0E1A",
            surface="#12172A", text="#E8F4FD", text_muted="#7B8FA8",
            danger="#FF2244", success="#00FF88", hud_bg="#00000088", hud_text="#00FFFF"
        ),
        "font_family": "'Orbitron', 'Share Tech Mono', monospace",
        "vibe": "Military sci-fi HUD — cyan glow accents on dark navy. Sharp edges.",
    },
    "platformer": {
        "palette": ColorPalette(
            primary="#FFD700", secondary="#FF6347", background="#87CEEB",
            surface="#FFFFFF", text="#2C2C2C", text_muted="#666666",
            danger="#FF2244", success="#32CD32", hud_bg="#FFFFFF99", hud_text="#1A1A1A"
        ),
        "font_family": "'Fredoka One', 'Nunito', sans-serif",
        "vibe": "Bright and cheerful. Chunky outlines. Cartoon platformer aesthetic.",
    },
    "rpg": {
        "palette": ColorPalette(
            primary="#C9A84C", secondary="#7B2D8B", background="#1A0F0A",
            surface="#2D1F15", text="#F5E6D3", text_muted="#A08060",
            danger="#CC2200", success="#44BB66", hud_bg="#1A0F0A99", hud_text="#C9A84C"
        ),
        "font_family": "'MedievalSharp', 'IM Fell English', serif",
        "vibe": "Dark fantasy — gold and purple. Aged parchment feel. Epic.",
    },
    "tycoon": {
        "palette": ColorPalette(
            primary="#FFD700", secondary="#2ECC71", background="#F5F0E8",
            surface="#FFFFFF", text="#1A1A1A", text_muted="#666666",
            danger="#E74C3C", success="#27AE60", hud_bg="#FFFFFFCC", hud_text="#1A1A1A"
        ),
        "font_family": "'Poppins', 'Inter', sans-serif",
        "vibe": "Clean and corporate. Gold currency. Green earnings. Wealth aesthetic.",
    },
    "horror": {
        "palette": ColorPalette(
            primary="#8B0000", secondary="#3D5A2A", background="#050505",
            surface="#0D0D0D", text="#CCCCCC", text_muted="#777777",
            danger="#CC0000", success="#3D7A3D", hud_bg="#00000099", hud_text="#CC3333"
        ),
        "font_family": "'Creepster', 'Special Elite', serif",
        "vibe": "Deep dark oppressive atmosphere. Red accents on near-black.",
    },
    "idle": {
        "palette": ColorPalette(
            primary="#A855F7", secondary="#EC4899", background="#F8F6FF",
            surface="#FFFFFF", text="#1A1A2E", text_muted="#6B7280",
            danger="#EF4444", success="#10B981", hud_bg="#FFFFFFDD", hud_text="#1A1A2E"
        ),
        "font_family": "'Nunito', 'Rubik', sans-serif",
        "vibe": "Soft pastels. Satisfying rounded buttons. Gradient accents.",
    },
    "racing": {
        "palette": ColorPalette(
            primary="#EF4444", secondary="#FBBF24", background="#111111",
            surface="#1F1F1F", text="#FFFFFF", text_muted="#999999",
            danger="#FF0000", success="#00FF44", hud_bg="#00000099", hud_text="#FBBF24"
        ),
        "font_family": "'Rajdhani', 'Exo 2', sans-serif",
        "vibe": "Speed. Aggressive red and yellow. Dark track background.",
    },
    "survival": {
        "palette": ColorPalette(
            primary="#8B6914", secondary="#4A7C59", background="#1A1208",
            surface="#2A1E0D", text="#E8D5B0", text_muted="#9B8B6A",
            danger="#CC2200", success="#4A9A5A", hud_bg="#1A120899", hud_text="#E8D5B0"
        ),
        "font_family": "'Cabin', 'Source Sans Pro', sans-serif",
        "vibe": "Earthy and rustic. Natural tones. Survival anxiety in red danger.",
    },
    "puzzle": {
        "palette": ColorPalette(
            primary="#3B82F6", secondary="#8B5CF6", background="#F0F4FF",
            surface="#FFFFFF", text="#1E293B", text_muted="#64748B",
            danger="#EF4444", success="#22C55E", hud_bg="#FFFFFFCC", hud_text="#1E293B"
        ),
        "font_family": "'Poppins', 'Quicksand', sans-serif",
        "vibe": "Clean and satisfying. Bright tile colors. Crisp UI.",
    },
    "tower_defense": {
        "palette": ColorPalette(
            primary="#10B981", secondary="#F59E0B", background="#1C2526",
            surface="#243030", text="#E8F5E9", text_muted="#78909C",
            danger="#F44336", success="#4CAF50", hud_bg="#1C252699", hud_text="#10B981"
        ),
        "font_family": "'Exo 2', 'Roboto Condensed', sans-serif",
        "vibe": "Strategic military green. Clear wave indicators. Tower upgrade panels.",
    },
    "fighting": {
        "palette": ColorPalette(
            primary="#FF4500", secondary="#4169E1", background="#0A0A0A",
            surface="#1A1A1A", text="#FFFFFF", text_muted="#AAAAAA",
            danger="#FF0000", success="#00FF00", hud_bg="#00000099", hud_text="#FFFFFF"
        ),
        "font_family": "'Bebas Neue', 'Impact', sans-serif",
        "vibe": "High contrast. Aggressive. Health bars at top. Minimal clutter during fight.",
    },
}

_DEFAULT_GENRE = "simulator"
_DEFAULT_PALETTE = ColorPalette(
    primary="#6366F1", secondary="#EC4899", background="#0F0F1A",
    surface="#1A1A2E", text="#F0F0FF", text_muted="#8888AA",
    danger="#EF4444", success="#22C55E", hud_bg="#0F0F1A99", hud_text="#F0F0FF"
)

# ── HUD layout templates per platform ────────────────────────────────────────

_HUD_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "roblox+lua": {
        "shooter":    HUDLayout("health_bar", "score + ammo", "wave_number", "action_buttons", "minimap", 18, 40),
        "tycoon":     HUDLayout("cash_display", "leaderboard_btn", "game_name", "upgrade_shop_btn", "settings", 20, 36),
        "rpg":        HUDLayout("health_mana_bars", "level + xp", "quest_tracker", "hotbar", "minimap", 16, 44),
        "obby":       HUDLayout("stage_counter", "timer", "level_name", "reset_btn", "lives", 18, 36),
        "default":    HUDLayout("health", "score", "level", "actions", "minimap", 18, 36),
    },
    "phaser+js": {
        "shooter":    HUDLayout("lives_display", "score", "wave_number", "empty", "empty", 20, 48),
        "platformer": HUDLayout("lives_display", "score", "level_name", "empty", "empty", 18, 44),
        "racing":     HUDLayout("position + lap", "timer", "speed_gauge", "empty", "empty", 20, 48),
        "default":    HUDLayout("health", "score", "level", "empty", "empty", 18, 40),
    },
    "godot+gdscript": {
        "platformer": HUDLayout("health_bar + lives", "score", "level_name", "empty", "empty", 20, 52),
        "shooter":    HUDLayout("health_bar", "score + wave", "ammo_count", "empty", "empty", 18, 48),
        "rpg":        HUDLayout("health_mana_stamina", "level + xp_bar", "quest_title", "hotbar_1_to_6", "minimap", 16, 48),
        "survival":   HUDLayout("health + hunger + thirst", "day_counter", "coordinates", "hotbar", "minimap", 16, 42),
        "default":    HUDLayout("health", "score", "level", "actions", "empty", 18, 44),
    },
    "pygame": {
        "default":    HUDLayout("lives", "score", "level", "empty", "empty", 20, 48),
    },
}


def _get_hud(platform: str, genre: str) -> HUDLayout:
    platform_huds = _HUD_TEMPLATES.get(platform, _HUD_TEMPLATES["pygame"])
    return platform_huds.get(genre, platform_huds.get("default",
           _HUD_TEMPLATES["pygame"]["default"]))


# ── LLM prompts ───────────────────────────────────────────────────────────────

_DESIGN_SYSTEM = """You are Prosper's Design Subagent.
Your job is to produce a DesignSpec JSON for a game.
Return ONLY valid JSON. No markdown fences. No prose.

The JSON must have these exact keys:
{
  "palette": {
    "primary": "#hex",
    "secondary": "#hex",
    "background": "#hex",
    "surface": "#hex",
    "text": "#hex",
    "text_muted": "#hex",
    "danger": "#hex",
    "success": "#hex",
    "hud_bg": "#hex_with_alpha_like_#00000088",
    "hud_text": "#hex"
  },
  "font_family": "css font stack",
  "vibe_notes": "2-3 sentence design brief for the scaffolder",
  "asset_prompts": [
    {"name": "player_sprite", "prompt": "pixel art ..."},
    ...
  ],
  "ui_components": ["HealthBar", "ScoreDisplay", ...]
}"""

_DESIGN_USER = """Game spec:
{spec_json}

Seed palette (adapt this for the game's exact description):
{seed_palette_json}

Platform: {platform}
Genre: {genre}
Description: {description}

Generate a DesignSpec with:
- A palette that PERFECTLY matches the game's genre + description mood
- 4-6 asset_prompts for key game visuals (player, enemy, background, collectible, etc.)
- 3-6 ui_components that the HUD needs
- 2-3 sentence vibe_notes describing the visual feel"""


# ── Main class ────────────────────────────────────────────────────────────────

class DesignSubagent:
    """
    Generates a DesignSpec for a game before scaffolding begins.
    Also handles visual revision when session screenshots reveal issues.
    """

    async def run(self, game_spec: Dict[str, Any]) -> DesignSpec:
        """Generate a complete DesignSpec for this game."""
        platform = game_spec.get("platform", "phaser+js")
        genre = game_spec.get("genre", "shooter")
        description = game_spec.get("description", "")

        # Get genre-seeded defaults
        defaults = _GENRE_DEFAULTS.get(genre, _GENRE_DEFAULTS.get("idle"))
        seed_palette = defaults["palette"] if defaults else _DEFAULT_PALETTE
        seed_font = defaults.get("font_family", "'Inter', sans-serif") if defaults else "'Inter', sans-serif"

        # Get HUD layout from template (no LLM needed — template is reliable)
        hud = _get_hud(platform, genre)

        try:
            raw = await llm_call(
                _DESIGN_USER.format(
                    spec_json=json.dumps(game_spec, indent=2),
                    seed_palette_json=json.dumps(asdict(seed_palette), indent=2),
                    platform=platform,
                    genre=genre,
                    description=description[:500],
                ),
                system=_DESIGN_SYSTEM,
                mode="think",
            )
            spec = self._parse_spec(raw, seed_palette, seed_font, hud)
            spec.raw_llm_output = raw
            return spec
        except Exception:
            # Graceful fallback to seeded defaults
            return self._fallback_spec(seed_palette, seed_font, hud, genre, platform)

    async def revise(
        self,
        current_spec: DesignSpec,
        vision_feedback: str,
        game_spec: Dict[str, Any],
    ) -> DesignSpec:
        """
        Given Gemini Vision feedback on a screenshot, revise the design spec.
        Called after GameVerifier screenshots the running game.
        """
        _REVISE_SYSTEM = (
            "You are Prosper's Design Subagent in revision mode.\n"
            "Given the current DesignSpec and visual feedback from a screenshot analysis, "
            "return an UPDATED DesignSpec JSON that addresses the visual issues.\n"
            "Return ONLY valid JSON. Same schema as before.\n"
            "Only change what the feedback says is wrong."
        )
        _REVISE_USER = (
            f"Current DesignSpec:\n{json.dumps(current_spec.to_dict(), indent=2)}\n\n"
            f"Gemini Vision feedback on the running game:\n{vision_feedback}\n\n"
            "Return updated DesignSpec JSON fixing the visual issues."
        )

        try:
            raw = await llm_call(_REVISE_USER, system=_REVISE_SYSTEM, mode="think")
            platform = game_spec.get("platform", "phaser+js")
            genre = game_spec.get("genre", "shooter")
            hud = _get_hud(platform, genre)
            return self._parse_spec(raw, current_spec.palette, current_spec.font_family, hud)
        except Exception:
            return current_spec  # keep current spec on failure

    # ── Parsers ────────────────────────────────────────────────────────────────

    def _parse_spec(
        self,
        raw: str,
        fallback_palette: ColorPalette,
        fallback_font: str,
        hud: HUDLayout,
    ) -> DesignSpec:
        data = _extract_json(raw)
        if not data:
            return self._fallback_spec(fallback_palette, fallback_font, hud, "unknown", "phaser+js")

        p = data.get("palette", {})
        palette = ColorPalette(
            primary=p.get("primary", fallback_palette.primary),
            secondary=p.get("secondary", fallback_palette.secondary),
            background=p.get("background", fallback_palette.background),
            surface=p.get("surface", fallback_palette.surface),
            text=p.get("text", fallback_palette.text),
            text_muted=p.get("text_muted", fallback_palette.text_muted),
            danger=p.get("danger", fallback_palette.danger),
            success=p.get("success", fallback_palette.success),
            hud_bg=p.get("hud_bg", fallback_palette.hud_bg),
            hud_text=p.get("hud_text", fallback_palette.hud_text),
        )
        return DesignSpec(
            palette=palette,
            hud=hud,
            font_family=data.get("font_family", fallback_font),
            font_family_mono="'JetBrains Mono', monospace",
            asset_prompts=data.get("asset_prompts", []),
            ui_components=data.get("ui_components", []),
            vibe_notes=data.get("vibe_notes", ""),
        )

    def _fallback_spec(
        self,
        palette: ColorPalette,
        font: str,
        hud: HUDLayout,
        genre: str,
        platform: str,
    ) -> DesignSpec:
        return DesignSpec(
            palette=palette,
            hud=hud,
            font_family=font,
            font_family_mono="'JetBrains Mono', monospace",
            asset_prompts=[
                {"name": "player_sprite", "prompt": f"pixel art {genre} player character, 64x64, transparent background"},
                {"name": "enemy_sprite",  "prompt": f"pixel art {genre} enemy, 64x64, transparent background"},
                {"name": "background",    "prompt": f"2D game background for {genre} game, tileable, atmospheric"},
                {"name": "collectible",   "prompt": f"shiny collectible item for {genre} game, 32x32 pixel art"},
            ],
            ui_components=["ScoreDisplay", "HealthBar", "PauseMenu"],
            vibe_notes=f"Default {genre} design. Platform: {platform}. "
                       "Use the palette for all HUD elements.",
        )


# ── Utility ────────────────────────────────────────────────────────────────────

def _extract_json(raw: str) -> Optional[Dict[str, Any]]:
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None
