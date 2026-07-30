"""
Constants Injector — Prosper v5.51
===============================
CC1-3: constants.js Injector

After the manifest is generated, the conductor injects a constants file
into every service before writing any logic files.

Features:
- Reads values from manifest
- Generates constants.js per service with correct values
- No magic numbers anywhere in generated code
- Every value is traceable to the GDD

Usage:
    injector = ConstantsInjector(manifest)
    constants_js = injector.generate_for_service("combat")
    # Write constants_js to combat/constants.js
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from core.build_manifest_generator import BuildManifest


# =============================================================================
# CONSTANTS INJECTOR
# =============================================================================

class ConstantsInjector:
    """
    Injects constants.js into every service based on the build manifest.

    The generated constants.js includes:
    - All numerical constants from the GDD
    - Ship class stats (for combat services)
    - Damage modifiers (for combat services)
    - Timers (for all services)
    - Costs (for economy services)
    - Population caps (for nation services)
    """

    def __init__(self, manifest: BuildManifest):
        """
        Initialize with a build manifest.

        Args:
            manifest: The build manifest from CC1-2
        """
        self.manifest = manifest
        self._service_constants: Dict[str, Dict[str, Any]] = {}

    def generate_for_service(self, service_name: str, service_type: Optional[str] = None) -> str:
        """
        Generate constants.js for a specific service.

        Args:
            service_name: Name of the service (e.g., "combat", "economy", "nation")
            service_type: Optional type hint (e.g., "combat", "economy", "movement")

        Returns:
            Complete constants.js file content as a string
        """
        # Determine which constants are relevant for this service
        relevant_constants = self._get_relevant_constants(service_name, service_type)

        # Generate the constants.js content
        return self._generate_constants_js(relevant_constants, service_name)

    def generate_all(self) -> Dict[str, str]:
        """
        Generate constants.js for all services in the manifest.

        Returns:
            Dictionary mapping service names to constants.js content
        """
        services = self.manifest.services
        result = {}

        for service in services:
            # Infer service type from name
            service_type = self._infer_service_type(service)
            result[service] = self.generate_for_service(service, service_type)

        return result

    def _get_relevant_constants(
        self, service_name: str, service_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get constants relevant to a specific service.

        Args:
            service_name: Name of the service
            service_type: Optional type hint

        Returns:
            Dictionary of relevant constants
        """
        # Always include basic metadata
        constants = {
            "GAME_NAME": json.dumps(self.manifest.game),
            "GAME_SCOPE": json.dumps(self.manifest.scope),
            "SERVER_COUNT": self.manifest.servers,
            "ESTIMATED_FILES": self.manifest.estimated_files,
            "MANIFEST_VERSION": json.dumps(self.manifest.manifest_version),
            "GDD_ID": json.dumps(self.manifest.gdd_id),
        }

        # Add timers (useful for most services)
        constants["TIMERS"] = self.manifest.timers

        # Add costs (useful for economy, combat, crafting)
        constants["COSTS"] = self.manifest.costs

        # Add population caps (useful for nation, community, social services)
        constants["POPULATION_CAPS"] = self.manifest.population_caps

        # Service-specific constants
        if service_type or service_name:
            actual_type = service_type or service_name.lower()

            # Combat-related services
            if actual_type in ["combat", "battle", "weapon", "damage", "fight"]:
                constants["SHIP_CLASSES"] = {k: v.to_dict() for k, v in self.manifest.ship_classes.items()}
                constants["DAMAGE_MODIFIERS"] = {k: v.to_dict() for k, v in self.manifest.damage_modifiers.items()}

            # Movement-related services
            if actual_type in ["movement", "travel", "navigation", "warp"]:
                constants["SHIP_CLASSES"] = {
                    k: {"warp_speed": v.warp_speed, "evasion": v.evasion}
                    for k, v in self.manifest.ship_classes.items()
                }
                # Add movement-specific timers
                movement_timers = {k: v for k, v in self.manifest.timers.items()
                                   if "warp" in k.lower() or "spool" in k.lower() or "cold" in k.lower()}
                constants["MOVEMENT_TIMERS"] = movement_timers

            # Nation/Community services
            if actual_type in ["nation", "community", "coalition", "social", "faction"]:
                constants["POPULATION_CAPS"] = self.manifest.population_caps

            # Economy services
            if actual_type in ["economy", "market", "trade", "currency", "crafting"]:
                constants["COSTS"] = self.manifest.costs

        # Add all numerical constants from the GDD
        constants["NUMERICAL_CONSTANTS"] = self.manifest.constants

        return constants

    def _generate_constants_js(
        self, constants: Dict[str, Any], service_name: str
    ) -> str:
        """
        Generate the constants.js file content.

        Args:
            constants: Dictionary of constants to include
            service_name: Name of the service (for header comment)

        Returns:
            Complete JavaScript file content
        """
        lines = []

        # Header
        lines.append("/**")
        lines.append(f" * Constants for {service_name} service")
        lines.append(f" * Generated by Prosper v5.51 Constants Injector (CC1-3)")
        lines.append(f" * From GDD: {self.manifest.gdd_id}")
        lines.append(f" * Game: {self.manifest.game}")
        lines.append(f" * Scope: {self.manifest.scope}")
        lines.append(" * All values are traceable to the original GDD")
        lines.append(" * NO MAGIC NUMBERS - Every value comes from the GDD")
        lines.append(" */")
        lines.append("")

        # Export statement
        lines.append("// =============================================================================")
        lines.append("// AUTO-GENERATED CONSTANTS - DO NOT EDIT MANUALLY")
        lines.append("// =============================================================================")
        lines.append("")
        lines.append("const Constants = {")

        # Add each constant
        for key, value in constants.items():
            if isinstance(value, str):
                lines.append(f"  {key}: {value},")
            elif isinstance(value, (int, float)):
                lines.append(f"  {key}: {value},")
            elif isinstance(value, bool):
                lines.append(f"  {key}: {str(value).lower()},")
            elif isinstance(value, dict):
                lines.append(f"  {key}: {json.dumps(value, indent=4)},")
            elif isinstance(value, list):
                lines.append(f"  {key}: {json.dumps(value, indent=4)},")
            else:
                lines.append(f"  {key}: {json.dumps(value)},")

        lines.append("};")
        lines.append("")

        # Export for ES modules
        lines.append("// =============================================================================")
        lines.append("// EXPORTS")
        lines.append("// =============================================================================")
        lines.append("")
        lines.append("module.exports = Constants;")
        lines.append("export default Constants;")
        lines.append("")

        # TypeScript type definitions (optional but helpful)
        lines.append("// =============================================================================")
        lines.append("// TYPE DEFINITIONS (for TypeScript users)")
        lines.append("// =============================================================================")
        lines.append("")
        lines.append("interface IConstants {")

        for key, value in constants.items():
            if isinstance(value, str):
                lines.append(f"  {key}: string;")
            elif isinstance(value, (int, float)):
                lines.append(f"  {key}: number;")
            elif isinstance(value, bool):
                lines.append(f"  {key}: boolean;")
            elif isinstance(value, dict):
                lines.append(f"  {key}: Record<string, any>;")
            elif isinstance(value, list):
                lines.append(f"  {key}: any[];")
            else:
                lines.append(f"  {key}: any;")

        lines.append("}")
        lines.append("")
        lines.append("declare const Constants: IConstants;")
        lines.append("")

        return "\n".join(lines)

    def _infer_service_type(self, service_name: str) -> str:
        """
        Infer the service type from its name.

        Args:
            service_name: Name of the service

        Returns:
            Inferred service type
        """
        service_lower = service_name.lower()

        if any(word in service_lower for word in ["combat", "battle", "fight", "weapon", "damage"]):
            return "combat"
        if any(word in service_lower for word in ["movement", "travel", "navigation", "warp", "fly"]):
            return "movement"
        if any(word in service_lower for word in ["nation", "community", "coalition", "social", "faction"]):
            return "nation"
        if any(word in service_lower for word in ["economy", "market", "trade", "currency", "crafting", "inventory"]):
            return "economy"
        if any(word in service_lower for word in ["auth", "login", "register", "user"]):
            return "auth"
        if any(word in service_lower for word in ["world", "server", "persistence", "database"]):
            return "backend"
        if any(word in service_lower for word in ["chat", "message", "communication"]):
            return "chat"

        return "general"


# =============================================================================
# ASYNC VERSION FOR CONDUCTOR INTEGRATION
# =============================================================================

class AsyncConstantsInjector(ConstantsInjector):
    """
    Async version of ConstantsInjector for use in async contexts.

    This is useful when the injector needs to be used within the Game Conductor's
    async build pipeline.
    """

    async def generate_all_async(self) -> Dict[str, str]:
        """
        Async version of generate_all.

        Returns:
            Dictionary mapping service names to constants.js content
        """
        # For now, just call the sync version
        # In the future, this could do async operations if needed
        return self.generate_all()


# =============================================================================
# SINGLETON AND CONVENIENCE FUNCTIONS
# =============================================================================

def create_injector(manifest: BuildManifest) -> ConstantsInjector:
    """
    Create a ConstantsInjector for a given manifest.

    Usage:
        from core.constants_injector import create_injector
        injector = create_injector(manifest)
        constants_js = injector.generate_for_service("combat")
    """
    return ConstantsInjector(manifest)


def generate_constants_for_service(
    manifest: BuildManifest,
    service_name: str,
    service_type: Optional[str] = None
) -> str:
    """
    Convenience function to generate constants.js for a service.

    Usage:
        from core.constants_injector import generate_constants_for_service
        constants_js = generate_constants_for_service(manifest, "combat")
    """
    injector = ConstantsInjector(manifest)
    return injector.generate_for_service(service_name, service_type)


# =============================================================================
# EXPORT
# =============================================================================

__all__ = [
    "ConstantsInjector",
    "AsyncConstantsInjector",
    "create_injector",
    "generate_constants_for_service",
]
