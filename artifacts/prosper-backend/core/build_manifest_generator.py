"""
Build Manifest Generator — Prosper v5.51
======================================
CC1-2: Build Manifest Generator

Outputs a structured JSON build manifest from the GDD analysis.
This is the second phase of CC1's work after the GDD Analysis Phase (CC1-1).

The manifest contains:
- Game name, scope, servers, services, estimated files
- Ship classes with all stats (for Celaris)
- Damage modifiers (kinetic/energy/explosive triad)
- Timers, costs, population caps
- All numerical constants extracted from GDD

This manifest is used by:
- CC1-3: constants.js Injector
- CC1-4: Scope Router
- The Game Conductor to build the game
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

from core.gdd_analysis_phase import GDDAnalysisResult, ShipClassSpec


# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class ShipClassManifest:
    """Ship class specification in the manifest."""
    hull: int = 0
    shields: int = 0
    armor: int = 0
    warp_speed: float = 0.0
    evasion: float = 0.0
    weapon_slots: int = 0
    module_slots: int = 0
    cargo_capacity: int = 0
    crew: int = 0
    cost: int = 0
    build_time: int = 0
    role: str = ""
    special_traits: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DamageModifierManifest:
    """Damage type modifier in the manifest."""
    Shield: float = 1.0
    Armor: float = 1.0
    Hull: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class BuildManifest:
    """
    Complete build manifest for Prosper v5.51.

    This is the output of CC1-2 (Build Manifest Generator) and is used as
    input for CC1-3 (constants.js Injector), CC1-4 (Scope Router), and the
    Game Conductor.

    Example structure matches the plan:
    {
        "game": "Celaris",
        "scope": "epic",
        "servers": 4,
        "services": 11,
        "estimated_files": 165,
        "ship_classes": {...},
        "damage_modifiers": {...},
        "timers": {...},
        "costs": {...},
        "population_caps": {...}
    }
    """
    game: str = ""
    scope: str = "epic"
    servers: int = 4
    services: List[str] = field(default_factory=list)
    estimated_files: int = 165

    # Ship classes (Celaris-specific)
    ship_classes: Dict[str, ShipClassManifest] = field(default_factory=dict)

    # Damage modifiers (Celaris-specific)
    damage_modifiers: Dict[str, DamageModifierManifest] = field(default_factory=dict)

    # Timers (Celaris-specific)
    timers: Dict[str, int] = field(default_factory=dict)

    # Costs (Celaris-specific)
    costs: Dict[str, int] = field(default_factory=dict)

    # Population caps (Celaris-specific)
    population_caps: Dict[str, int] = field(default_factory=dict)

    # All numerical constants
    constants: Dict[str, Any] = field(default_factory=dict)

    # Metadata
    gdd_id: str = ""
    analysis_timestamp: float = 0.0
    manifest_version: str = "v5.51"

    def to_dict(self) -> Dict[str, Any]:
        """Convert manifest to dictionary."""
        return {
            "game": self.game,
            "scope": self.scope,
            "servers": self.servers,
            "services": self.services,
            "estimated_files": self.estimated_files,
            "ship_classes": {k: v.to_dict() for k, v in self.ship_classes.items()},
            "damage_modifiers": {k: v.to_dict() for k, v in self.damage_modifiers.items()},
            "timers": self.timers,
            "costs": self.costs,
            "population_caps": self.population_caps,
            "constants": self.constants,
            "gdd_id": self.gdd_id,
            "analysis_timestamp": self.analysis_timestamp,
            "manifest_version": self.manifest_version,
        }

    def to_json(self, indent: int = 2) -> str:
        """Convert manifest to JSON string."""
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_analysis(cls, analysis: GDDAnalysisResult) -> "BuildManifest":
        """
        Create a BuildManifest from a GDDAnalysisResult.

        This is the main entry point for CC1-2.
        """
        # Convert ship classes
        ship_classes = {}
        for name, spec in analysis.ship_classes.items():
            ship_classes[name] = ShipClassManifest(
                hull=spec.hull,
                shields=spec.shields,
                armor=spec.armor,
                warp_speed=spec.warp_speed,
                evasion=spec.evasion,
                weapon_slots=spec.weapon_slots,
                module_slots=spec.module_slots,
                cargo_capacity=spec.cargo_capacity,
                crew=spec.crew,
                cost=spec.cost,
                build_time=spec.build_time,
                role=spec.role,
                special_traits=spec.special_traits,
            )

        # Convert damage modifiers
        damage_modifiers = {}
        for damage_type, mod in analysis.damage_modifiers.items():
            damage_modifiers[damage_type] = DamageModifierManifest(
                Shield=mod.shield_modifier,
                Armor=mod.armor_modifier,
                Hull=mod.hull_modifier,
            )

        # Create manifest
        return cls(
            game=analysis.game_name,
            scope=analysis.scope,
            servers=analysis.server_count,
            services=analysis.service_list,
            estimated_files=analysis.estimated_files,
            ship_classes=ship_classes,
            damage_modifiers=damage_modifiers,
            timers=analysis.timers,
            costs=analysis.costs,
            population_caps=analysis.population_caps,
            constants=analysis.numerical_constants,
            gdd_id=analysis.gdd_id,
            analysis_timestamp=analysis.analysis_timestamp,
        )


# =============================================================================
# MANIFEST GENERATOR
# =============================================================================

class BuildManifestGenerator:
    """
    Generator class for creating build manifests from GDD analysis results.

    Usage:
        generator = BuildManifestGenerator()
        analysis = await analyzer.analyze("celaris-gdd-123")
        manifest = generator.generate(analysis)
        print(manifest.to_json())
    """

    def __init__(self):
        """Initialize the generator."""
        pass

    def generate(self, analysis: GDDAnalysisResult) -> BuildManifest:
        """
        Generate a build manifest from a GDD analysis result.

        This is the main method for CC1-2.
        """
        return BuildManifest.from_analysis(analysis)

    def generate_from_gdd_id(self, gdd_id: str, base_url: str = "http://localhost:8000") -> BuildManifest:
        """
        Convenience method: fetch GDD, analyze, and generate manifest.

        This combines CC1-1 and CC1-2 into one call.
        """
        from core.gdd_analysis_phase import GDDAnalyzer
        import asyncio

        async def _generate():
            analyzer = GDDAnalyzer(base_url=base_url)
            analysis = await analyzer.analyze(gdd_id)
            return self.generate(analysis)

        return asyncio.run(_generate())


# =============================================================================
# SINGLETON INSTANCE
# =============================================================================

# Create a singleton instance for easy use
_generator = BuildManifestGenerator()


def generate_manifest(analysis: GDDAnalysisResult) -> BuildManifest:
    """
    Convenience function to generate a build manifest.

    Usage:
        from core.build_manifest_generator import generate_manifest
        manifest = generate_manifest(analysis)
        print(manifest.to_json())
    """
    return _generator.generate(analysis)


# =============================================================================
# EXPORT
# =============================================================================

__all__ = [
    "BuildManifest",
    "BuildManifestGenerator",
    "ShipClassManifest",
    "DamageModifierManifest",
    "generate_manifest",
]
