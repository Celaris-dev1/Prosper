"""
Scope Router — Prosper v5.51
==========================
CC1-4: Scope Router

Logic that reads the scope field from the manifest and routes to the correct
build template.

Routing:
- small  → 1 server template
- medium → 2 server template
- large  → 3 server template
- epic   → 4 server template (Celaris reference)

This determines:
- Number of server instances to create
- Which template files to use
- How many services per server
- Resource allocation per server
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from core.build_manifest_generator import BuildManifest


# =============================================================================
# SCOPE DEFINITIONS
# =============================================================================

class Scope(str, Enum):
    """Game scope levels."""
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    EPIC = "epic"


@dataclass
class ServerTemplate:
    """Template configuration for a single server."""
    server_number: int
    name: str
    services: List[str]
    port: int
    db_port: int = 5432
    cache_port: int = 6379
    host: str = "localhost"
    is_primary: bool = False


@dataclass
class ScopeTemplate:
    """Template configuration for a scope level."""
    scope: Scope
    server_count: int
    servers: List[ServerTemplate]
    min_files: int
    max_files: int
    description: str


# =============================================================================
# TEMPLATE DEFINITIONS
# =============================================================================

# Small scope: 1 server, ~20 files
SMALL_TEMPLATE = ScopeTemplate(
    scope=Scope.SMALL,
    server_count=1,
    servers=[
        ServerTemplate(
            server_number=1,
            name="game-server",
            services=["auth", "game", "persistence"],
            port=8000,
            is_primary=True,
        )
    ],
    min_files=15,
    max_files=30,
    description="Single-player platformer or simple game",
)

# Medium scope: 2 servers, ~50 files
MEDIUM_TEMPLATE = ScopeTemplate(
    scope=Scope.MEDIUM,
    server_count=2,
    servers=[
        ServerTemplate(
            server_number=1,
            name="auth-server",
            services=["auth", "user-management", "session"],
            port=8000,
            is_primary=True,
        ),
        ServerTemplate(
            server_number=2,
            name="game-server",
            services=["game", "persistence", "matchmaking"],
            port=8001,
        ),
    ],
    min_files=40,
    max_files=70,
    description="Multiplayer shooter or moderate complexity game",
)

# Large scope: 3 servers, ~90 files
LARGE_TEMPLATE = ScopeTemplate(
    scope=Scope.LARGE,
    server_count=3,
    servers=[
        ServerTemplate(
            server_number=1,
            name="auth-server",
            services=["auth", "user-management", "session"],
            port=8000,
            is_primary=True,
        ),
        ServerTemplate(
            server_number=2,
            name="game-server",
            services=["game", "combat", "movement", "persistence"],
            port=8001,
        ),
        ServerTemplate(
            server_number=3,
            name="world-server",
            services=["world", "matchmaking", "chat"],
            port=8002,
        ),
    ],
    min_files=70,
    max_files=110,
    description="MMO-lite with guilds or complex multiplayer game",
)

# Epic scope: 4 servers, 120-165+ files (Celaris reference)
EPIC_TEMPLATE = ScopeTemplate(
    scope=Scope.EPIC,
    server_count=4,
    servers=[
        ServerTemplate(
            server_number=1,
            name="auth-server",
            services=["auth", "user-management", "session", "credentials"],
            port=8000,
            is_primary=True,
        ),
        ServerTemplate(
            server_number=2,
            name="combat-server",
            services=["combat", "damage-calculator", "hit-detection", "weapons"],
            port=8001,
        ),
        ServerTemplate(
            server_number=3,
            name="world-server",
            services=["world", "movement", "navigation", "warp", "collision"],
            port=8002,
        ),
        ServerTemplate(
            server_number=4,
            name="economy-server",
            services=["economy", "market", "trade", "crafting", "inventory", "nation", "coalition"],
            port=8003,
        ),
    ],
    min_files=120,
    max_files=200,
    description="Epic scope - Celaris benchmark (4 servers, 11+ services, 120-165+ files)",
)

# Template registry
TEMPLATES: Dict[Scope, ScopeTemplate] = {
    Scope.SMALL: SMALL_TEMPLATE,
    Scope.MEDIUM: MEDIUM_TEMPLATE,
    Scope.LARGE: LARGE_TEMPLATE,
    Scope.EPIC: EPIC_TEMPLATE,
}


# =============================================================================
# SCOPE ROUTER
# =============================================================================

class ScopeRouter:
    """
    Routes builds to the correct template based on scope.

    Usage:
        router = ScopeRouter(manifest)
        template = router.get_template()
        server_configs = router.get_server_configurations()
    """

    def __init__(self, manifest: BuildManifest):
        """
        Initialize with a build manifest.

        Args:
            manifest: The build manifest from CC1-2
        """
        self.manifest = manifest
        self._template: Optional[ScopeTemplate] = None

    def get_scope(self) -> Scope:
        """Get the scope from the manifest."""
        try:
            return Scope(self.manifest.scope.lower())
        except ValueError:
            # Default to epic for unknown scopes
            return Scope.EPIC

    def get_template(self) -> ScopeTemplate:
        """
        Get the template for the current scope.

        Returns:
            ScopeTemplate for the manifest's scope
        """
        if self._template is None:
            scope = self.get_scope()
            self._template = TEMPLATES.get(scope, EPIC_TEMPLATE)
        return self._template

    def get_server_configurations(self) -> List[ServerTemplate]:
        """
        Get the server configurations for the current scope.

        Returns:
            List of ServerTemplate objects
        """
        return self.get_template().servers

    def get_server_count(self) -> int:
        """
        Get the number of servers for the current scope.

        Returns:
            Number of servers
        """
        return self.get_template().server_count

    def get_min_files(self) -> int:
        """
        Get the minimum expected file count for the current scope.

        Returns:
            Minimum file count
        """
        return self.get_template().min_files

    def get_max_files(self) -> int:
        """
        Get the maximum expected file count for the current scope.

        Returns:
            Maximum file count
        """
        return self.get_template().max_files

    def should_include_service(self, service_name: str) -> bool:
        """
        Check if a service should be included in the current scope.

        Args:
            service_name: Name of the service to check

        Returns:
            True if the service should be included
        """
        template = self.get_template()
        for server in template.servers:
            if service_name in server.services:
                return True
        return False

    def get_server_for_service(self, service_name: str) -> Optional[ServerTemplate]:
        """
        Get the server that hosts a specific service.

        Args:
            service_name: Name of the service

        Returns:
            ServerTemplate that hosts the service, or None if not found
        """
        template = self.get_template()
        for server in template.servers:
            if service_name in server.services:
                return server
        return None

    def get_services_for_server(self, server_number: int) -> List[str]:
        """
        Get the list of services for a specific server.

        Args:
            server_number: Server number (1-indexed)

        Returns:
            List of service names
        """
        template = self.get_template()
        for server in template.servers:
            if server.server_number == server_number:
                return server.services
        return []

    def validate_file_count(self, actual_files: int) -> Dict[str, Any]:
        """
        Validate that the actual file count matches the expected range.

        Args:
            actual_files: The actual number of files generated

        Returns:
            Dictionary with validation results
        """
        template = self.get_template()
        min_files = template.min_files
        max_files = template.max_files

        is_valid = min_files <= actual_files <= max_files

        return {
            "valid": is_valid,
            "actual_files": actual_files,
            "min_files": min_files,
            "max_files": max_files,
            "scope": self.manifest.scope,
            "message": (
                f"File count {actual_files} is within expected range [{min_files}, {max_files}]"
                if is_valid
                else f"File count {actual_files} is OUTSIDE expected range [{min_files}, {max_files}]"
            ),
        }


# =============================================================================
# TEMPLATE CUSTOMIZATION
# =============================================================================

class CustomScopeTemplate(ScopeTemplate):
    """
    Custom scope template that can be configured at runtime.

    This allows for custom scope definitions beyond the default four.
    """

    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> "CustomScopeTemplate":
        """
        Create a CustomScopeTemplate from a dictionary configuration.

        Args:
            config: Dictionary with template configuration

        Returns:
            CustomScopeTemplate instance
        """
        scope = Scope(config.get("scope", "custom"))
        server_count = config.get("server_count", 1)
        min_files = config.get("min_files", 20)
        max_files = config.get("max_files", 100)
        description = config.get("description", "Custom scope")

        servers = []
        for i, server_config in enumerate(config.get("servers", [])):
            servers.append(ServerTemplate(
                server_number=server_config.get("server_number", i + 1),
                name=server_config.get("name", f"server-{i + 1}"),
                services=server_config.get("services", []),
                port=server_config.get("port", 8000 + i),
                db_port=server_config.get("db_port", 5432 + i),
                cache_port=server_config.get("cache_port", 6379 + i),
                host=server_config.get("host", "localhost"),
                is_primary=server_config.get("is_primary", i == 0),
            ))

        return cls(
            scope=scope,
            server_count=server_count,
            servers=servers,
            min_files=min_files,
            max_files=max_files,
            description=description,
        )


# =============================================================================
# SINGLETON AND CONVENIENCE FUNCTIONS
# =============================================================================

def create_router(manifest: BuildManifest) -> ScopeRouter:
    """
    Create a ScopeRouter for a given manifest.

    Usage:
        from core.scope_router import create_router
        router = create_router(manifest)
        template = router.get_template()
    """
    return ScopeRouter(manifest)


def get_template_for_scope(scope: str) -> ScopeTemplate:
    """
    Get the template for a given scope string.

    Usage:
        from core.scope_router import get_template_for_scope
        template = get_template_for_scope("epic")
    """
    try:
        scope_enum = Scope(scope.lower())
        return TEMPLATES.get(scope_enum, EPIC_TEMPLATE)
    except ValueError:
        return EPIC_TEMPLATE


def route_build(manifest: BuildManifest) -> ScopeTemplate:
    """
    Route a build to the correct template based on its scope.

    This is a convenience function that combines ScopeRouter creation
    and template retrieval.

    Usage:
        from core.scope_router import route_build
        template = route_build(manifest)
    """
    router = ScopeRouter(manifest)
    return router.get_template()


# =============================================================================
# EXPORT
# =============================================================================

__all__ = [
    "Scope",
    "ScopeTemplate",
    "ServerTemplate",
    "ScopeRouter",
    "CustomScopeTemplate",
    "create_router",
    "get_template_for_scope",
    "route_build",
    "TEMPLATES",
    "SMALL_TEMPLATE",
    "MEDIUM_TEMPLATE",
    "LARGE_TEMPLATE",
    "EPIC_TEMPLATE",
]
