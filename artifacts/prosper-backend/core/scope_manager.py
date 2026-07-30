"""
Scope Manager - Controls which features are enabled based on license scopes
Prosper 4.0 Production Ready
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Set, Optional
from dataclasses import dataclass, asdict
from enum import Enum


class Scope(str, Enum):
    """Available feature scopes in Prosper"""
    GAME_DEV = "game_dev"
    LLM_ORCHESTRATION = "llm_orchestration"
    CONTENT_CREATION = "content_creation"
    DATA_PIPELINE = "data_pipeline"
    TEAM_COLLABORATION = "team_collaboration"


@dataclass
class ScopeFeatures:
    """Features enabled for a specific scope"""
    ui_pages: List[str]
    routes: List[str]
    db_tables: List[str]
    workers: List[str]
    enabled: bool = True


class ScopeConfig:
    """Manages scope configuration for the Prosper installation"""
    
    SCOPE_DEFINITIONS = {
        Scope.GAME_DEV: ScopeFeatures(
            ui_pages=[
                "game",
                "roblox",
                "game_assets",
                "game_conductor",
                "build",
                "qa",
                "design",
                "inspector"
            ],
            routes=[
                "/api/game",
                "/api/roblox",
                "/api/game/conductor",
                "/api/validation",
                "/build",
                "/qa",
                "/design"
            ],
            db_tables=[
                "games",
                "game_builds",
                "roblox_modules",
                "game_validations",
                "test_results"
            ],
            workers=[
                "game_conductor",
                "roblox_validator",
                "game_builder",
                "qa_runner"
            ]
        ),
        Scope.LLM_ORCHESTRATION: ScopeFeatures(
            ui_pages=[
                "conductor_gui",
                "run",
                "autonomous",
                "memory",
                "think",
                "foreman"
            ],
            routes=[
                "/api/conductor",
                "/api/run",
                "/api/autonomous",
                "/api/memory",
                "/api/think"
            ],
            db_tables=[
                "jobs",
                "job_queue",
                "orchestration_logs",
                "memory_events",
                "execution_trace"
            ],
            workers=[
                "conductor",
                "autonomous_runner",
                "memory_manager",
                "job_processor"
            ]
        ),
        Scope.CONTENT_CREATION: ScopeFeatures(
            ui_pages=[
                "broll",
                "youtube",
                "viral",
                "capcut",
                "remotion",
                "render"
            ],
            routes=[
                "/api/broll",
                "/api/youtube",
                "/api/viral",
                "/api/capcut",
                "/api/render"
            ],
            db_tables=[
                "video_projects",
                "video_renders",
                "content_metadata",
                "publish_logs"
            ],
            workers=[
                "video_renderer",
                "youtube_uploader",
                "capcut_sync"
            ]
        ),
        Scope.DATA_PIPELINE: ScopeFeatures(
            ui_pages=[
                "analyze",
                "archive",
                "database",
                "search"
            ],
            routes=[
                "/api/analyze",
                "/api/archive",
                "/api/database",
                "/api/search"
            ],
            db_tables=[
                "data_sources",
                "archive_data",
                "search_index",
                "analytics_events"
            ],
            workers=[
                "data_analyzer",
                "archive_manager",
                "search_indexer"
            ]
        ),
        Scope.TEAM_COLLABORATION: ScopeFeatures(
            ui_pages=[
                "team",
                "projects",
                "chat",
                "memory_browser",
                "dashboard"
            ],
            routes=[
                "/api/team",
                "/api/projects",
                "/api/chat",
                "/api/memory"
            ],
            db_tables=[
                "teams",
                "team_members",
                "chat_messages",
                "shared_memory",
                "audit_logs"
            ],
            workers=[
                "team_coordinator",
                "chat_processor",
                "audit_logger"
            ]
        )
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize scope configuration
        
        Args:
            config_path: Path to scopes.json file. If None, uses default location.
        """
        self.config_dir = Path(config_path or os.getenv(
            "PROSPER_CONFIG_DIR",
            str(Path.home() / ".prosper" / "config")
        ))
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "scopes.json"
        self._config = self._load_config()

    def _load_config(self) -> Dict:
        """Load scopes from config file or create default"""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return self._create_default_config()
        return self._create_default_config()

    def _create_default_config(self) -> Dict:
        """Create default configuration (all scopes enabled)"""
        return {
            "scopes": [scope.value for scope in Scope],
            "features": {
                scope.value: asdict(features) 
                for scope, features in self.SCOPE_DEFINITIONS.items()
            },
            "license": {
                "valid": False,
                "expiry": None,
                "customer_id": None
            }
        }

    def save_config(self):
        """Save current configuration to file"""
        with open(self.config_file, "w") as f:
            json.dump(self._config, f, indent=2)

    def set_scopes(self, scopes: List[str]):
        """Set enabled scopes"""
        valid_scopes = [s.value for s in Scope]
        scopes = [s for s in scopes if s in valid_scopes]
        
        self._config["scopes"] = scopes
        
        # Update features
        for scope_name, features in self.SCOPE_DEFINITIONS.items():
            self._config["features"][scope_name.value]["enabled"] = scope_name.value in scopes
        
        self.save_config()

    def set_license(self, license_info: Dict):
        """Update license information"""
        self._config["license"].update(license_info)
        self.save_config()

    def get_enabled_scopes(self) -> List[str]:
        """Get list of enabled scope names"""
        return self._config["scopes"]

    def is_scope_enabled(self, scope: str) -> bool:
        """Check if a scope is enabled"""
        return scope in self._config["scopes"]

    def get_enabled_routes(self) -> Set[str]:
        """Get all routes for enabled scopes"""
        routes = set()
        for scope in self.get_enabled_scopes():
            if scope in self._config["features"]:
                routes.update(self._config["features"][scope].get("routes", []))
        return routes

    def get_enabled_pages(self) -> Set[str]:
        """Get all UI pages for enabled scopes"""
        pages = set()
        for scope in self.get_enabled_scopes():
            if scope in self._config["features"]:
                pages.update(self._config["features"][scope].get("ui_pages", []))
        return pages

    def get_enabled_tables(self) -> Set[str]:
        """Get all database tables for enabled scopes"""
        tables = set()
        for scope in self.get_enabled_scopes():
            if scope in self._config["features"]:
                tables.update(self._config["features"][scope].get("db_tables", []))
        return tables

    def get_enabled_workers(self) -> Set[str]:
        """Get all workers for enabled scopes"""
        workers = set()
        for scope in self.get_enabled_scopes():
            if scope in self._config["features"]:
                workers.update(self._config["features"][scope].get("workers", []))
        return workers

    def get_config(self) -> Dict:
        """Get full configuration"""
        return self._config

    def requires_scope(self, scope: str) -> bool:
        """Decorator helper - check if scope is enabled"""
        return self.is_scope_enabled(scope)


# Global instance
_scope_manager: Optional[ScopeConfig] = None


def get_scope_manager() -> ScopeConfig:
    """Get or create global scope manager"""
    global _scope_manager
    if _scope_manager is None:
        _scope_manager = ScopeConfig()
    return _scope_manager


def initialize_scopes(config_path: Optional[str] = None) -> ScopeConfig:
    """Initialize scope manager with optional custom path"""
    global _scope_manager
    _scope_manager = ScopeConfig(config_path)
    return _scope_manager
