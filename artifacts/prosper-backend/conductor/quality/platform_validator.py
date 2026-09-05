"""
Platform Validator — Quality Control Layer 1
============================================
Validates that the chosen platform matches user spec.

Prevents issues like:
- User requests "Phaser 3 + JavaScript" → builder generates Godot + GDScript
- User requests "Roblox Luau" → builder generates Python backend

This runs EARLY at decomposition time to fail fast.
"""
from dataclasses import dataclass
from typing import List, Optional
import re


@dataclass
class PlatformValidationResult:
    valid: bool
    requested_platform: Optional[str]
    detected_platform: Optional[str]
    errors: List[str]


# Platform keyword mappings
PLATFORM_KEYWORDS = {
    "phaser": ["phaser", "phaser3", "phaser 3", "javascript game", "js game"],
    "godot": ["godot", "gdscript"],
    "roblox": ["roblox", "luau", "roblox studio"],
    "unity": ["unity", "c#", "unity3d"],
    "unreal": ["unreal", "unreal engine", "ue4", "ue5"],
    "pygame": ["pygame", "python game"],
    "love2d": ["love2d", "löve", "lua game"],
    "threejs": ["three.js", "threejs", "webgl"],
    "babylonjs": ["babylon.js", "babylonjs"],
    "generic-web": ["html", "css", "javascript", "typescript", "web"],
    "generic-backend": ["api", "backend", "server", "rest", "graphql"],
}

# Reverse mapping: file extension → platform
FILE_EXTENSION_PLATFORMS = {
    ".gd": "godot",
    ".tscn": "godot",
    ".godot": "godot",
    ".lua": "roblox",  # or love2d, but roblox more common
    ".rbxl": "roblox",
    ".rbxm": "roblox",
    ".js": "phaser",  # or generic-web
    ".ts": "phaser",
    ".cs": "unity",
    ".py": "pygame",  # or generic-backend
}


def detect_platform_from_spec(user_spec: str) -> Optional[str]:
    """
    Parse user spec to detect requested platform.

    Returns platform slug or None if unclear.
    """
    spec_lower = user_spec.lower()

    # Check each platform's keywords
    for platform, keywords in PLATFORM_KEYWORDS.items():
        for keyword in keywords:
            if keyword in spec_lower:
                return platform

    return None


def detect_platform_from_plan(plan_units: list) -> Optional[str]:
    """
    Detect platform from decomposer's unit plan.

    Checks:
    - Explicit platform field on units
    - File deliverables (e.g., ".gd" → Godot)
    - Unit names (e.g., "godot-player-controller")
    """
    platforms_found = set()

    for unit in plan_units:
        # Check explicit platform field
        if hasattr(unit, 'platform') and unit.platform:
            platforms_found.add(unit.platform)

        # Check deliverables for file extensions
        deliverables = getattr(unit, 'deliverables', [])
        for deliverable in deliverables:
            for ext, platform in FILE_EXTENSION_PLATFORMS.items():
                if ext in deliverable.lower():
                    platforms_found.add(platform)

        # Check unit id/title for platform keywords
        unit_text = f"{unit.id} {unit.title}".lower()
        for platform, keywords in PLATFORM_KEYWORDS.items():
            if any(kw in unit_text for kw in keywords):
                platforms_found.add(platform)

    # If multiple platforms found, pick the most specific
    # (e.g., "phaser" beats "generic-web")
    if not platforms_found:
        return None

    # Priority: game engines > generic platforms
    priority = ["roblox", "godot", "unity", "unreal", "phaser", "pygame",
                "love2d", "threejs", "babylonjs", "generic-web", "generic-backend"]

    for p in priority:
        if p in platforms_found:
            return p

    return list(platforms_found)[0]


def validate_platform_match(user_spec: str, plan_units: list) -> PlatformValidationResult:
    """
    Validate that decomposer's platform choice matches user spec.

    Returns validation result with errors if mismatch detected.
    """
    requested = detect_platform_from_spec(user_spec)
    detected = detect_platform_from_plan(plan_units)

    errors = []

    # If we can't detect either, pass (assume generic)
    if not requested and not detected:
        return PlatformValidationResult(
            valid=True,
            requested_platform=None,
            detected_platform=None,
            errors=[]
        )

    # If only one side detected, warn but don't fail
    if requested and not detected:
        errors.append(
            f"User requested '{requested}' but decomposer plan has no clear platform. "
            f"Verify units target {requested}."
        )
        return PlatformValidationResult(
            valid=True,  # Soft warning, not hard fail
            requested_platform=requested,
            detected_platform=None,
            errors=errors
        )

    if not requested and detected:
        # User didn't specify, decomposer picked one — OK
        return PlatformValidationResult(
            valid=True,
            requested_platform=None,
            detected_platform=detected,
            errors=[]
        )

    # Both detected: check for mismatch
    if requested != detected:
        # Check if they're compatible (e.g., "phaser" and "generic-web")
        compatible_groups = [
            {"phaser", "threejs", "babylonjs", "generic-web"},
            {"roblox"},
            {"godot"},
            {"unity"},
            {"pygame", "generic-backend"},
        ]

        compatible = False
        for group in compatible_groups:
            if requested in group and detected in group:
                compatible = True
                break

        if not compatible:
            errors.append(
                f"Platform mismatch: user requested '{requested}' but decomposer "
                f"planned for '{detected}'. Units will generate wrong code."
            )
            return PlatformValidationResult(
                valid=False,
                requested_platform=requested,
                detected_platform=detected,
                errors=errors
            )

    # Match or compatible
    return PlatformValidationResult(
        valid=True,
        requested_platform=requested,
        detected_platform=detected,
        errors=[]
    )


def enforce_platform_on_units(plan_units: list, target_platform: str) -> None:
    """
    Force all units to use the target platform.

    Mutates units in place to set correct platform field.
    """
    for unit in plan_units:
        unit.platform = target_platform

        # Also update deliverables if they reference wrong extensions
        if hasattr(unit, 'deliverables'):
            # This is a shallow fix — builder will still need to know platform
            # We just ensure the unit metadata is consistent
            pass


# Normalize platform slugs: "phaser+js" -> "phaser", "godot+gdscript" -> "godot",
# "roblox+lua" -> "roblox", etc.
_PLATFORM_NORMALIZE = {
    "phaser+js": "phaser",
    "phaser": "phaser",
    "godot+gdscript": "godot",
    "godot": "godot",
    "roblox+lua": "roblox",
    "roblox": "roblox",
    "unity+csharp": "unity",
    "unity": "unity",
    "pygame+python": "pygame",
    "pygame": "pygame",
    # three.js: previously detectable from a description (PLATFORM_KEYWORDS)
    # but NOT normalizable — spec.platform="three.js" fell through unchanged,
    # decomposer templates didn't recognize it, and builds silently shipped
    # Phaser. Normalize both spellings to the canonical "threejs" slug used
    # by PLATFORM_KEYWORDS/compatible-groups/game_genre_profile.
    "three.js": "threejs",
    "threejs": "threejs",
    "threejs+js": "threejs",
    "three.js+js": "threejs",
    "babylon.js": "babylonjs",
    "babylonjs": "babylonjs",
}


def resolve_platform(spec_platform: Optional[str], user_description: str) -> tuple[Optional[str], List[str]]:
    """
    Resolve the target platform from explicit spec.platform OR detect it from the
    user's description.

    Guards against the single most common wrong-platform failure: an empty /
    unset spec.platform silently falling back to Godot even when the description
    explicitly asks for "Phaser 3 + JavaScript".

    Args:
        spec_platform: The platform field on the ProjectSpec (may be None/"").
        user_description: The user's game description text.

    Returns:
        (resolved_platform, warnings)
        resolved_platform is the canonical platform slug (e.g. "phaser"), or None
        if nothing could be resolved (caller's existing default stands).
        warnings contains human-readable advisories.
    """
    warnings: List[str] = []

    # Canonicalize explicit spec.platform.
    explicit = None
    if spec_platform:
        explicit = _PLATFORM_NORMALIZE.get(spec_platform.strip().lower(), spec_platform.strip().lower())

    # Detect platform the user asked for in the description.
    detected = detect_platform_from_spec(user_description)

    # Case 1: explicit platform given — it is authoritative. But if the
    # description explicitly names a DIFFERENT engine, flag the mismatch.
    if explicit:
        if detected and detected != explicit and not _platforms_compatible(detected, explicit):
            warnings.append(
                f"Platform mismatch: spec.platform='{spec_platform}' (→ {explicit}) "
                f"but description asks for '{detected}'. Using explicit spec.platform={explicit}; "
                f"verify this is intended."
            )
        return explicit, warnings

    # Case 2: no explicit platform. Detect from description to override the
    # generic/godot default instead of silently building the wrong engine.
    if detected:
        if detected in ("generic-web", "generic-backend"):
            return None, warnings  # Too generic to pin; keep default.
        warnings.append(
            f"No explicit spec.platform; detected platform '{detected}' from description. "
            f"Using it instead of the default."
        )
        return detected, warnings

    # Case 3: can't detect anything. Leave the caller's default in place.
    return None, warnings


def _platforms_compatible(a: str, b: str) -> bool:
    """Whether two platform slugs are interchangeable (e.g. generic web vs phaser)."""
    compatible_groups = [
        {"phaser", "threejs", "babylonjs", "generic-web"},
        {"pygame", "generic-backend"},
    ]
    for group in compatible_groups:
        if a in group and b in group:
            return True
    return False
