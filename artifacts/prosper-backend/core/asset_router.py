"""
core/asset_router.py
====================
Phase C — Asset Acquisition Router

A specialized router that, based on the detected game genre/platform,
dispatches the existing Node.js agent service (Puppeteer-based) to browse
free game-asset sites and download matching sprite/model, sound effect,
and music assets needed for the build.

Source pool (license-filtered, CC0/royalty-free only):
- Assets/sprites/models: OpenGameArt, Kenney.nl, itch.io (free asset packs)
- SFX: Freesound.org, Kenney Audio packs
- Music: incompetech (Kevin MacLeod, CC-BY), Freesound, OpenGameArt audio section

Trigger point: after genre/platform detection (game_architect.py) and before
or alongside the parallel generation phase, so assets are ready by the time
the stitched ZIP is assembled.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import httpx

from core.gdd_parser import GDDBuildSpec


# ── License Types ─────────────────────────────────────────────────────────────

class AssetLicense(str, Enum):
    """Supported asset licenses."""
    CC0 = "CC0"  # Public domain / no attribution required
    CC_BY = "CC-BY"  # Attribution required
    CC_BY_SA = "CC-BY-SA"  # Attribution + ShareAlike
    FREE_COMMERCIAL = "Free for Commercial Use"
    MIT = "MIT"
    UNKNOWN = "Unknown"


# CC0 and CC-BY are allowed for commercial use
ALLOWED_LICENSES = {AssetLicense.CC0, AssetLicense.CC_BY, AssetLicense.FREE_COMMERCIAL, AssetLicense.MIT}


# ── Asset Types ──────────────────────────────────────────────────────────────

class AssetType(str, Enum):
    """Asset type categories."""
    SPRITE = "sprite"
    MODEL = "model"
    TEXTURE = "texture"
    SFX = "sfx"
    MUSIC = "music"
    UI = "ui"
    FONT = "font"


# ── Source Configurations ────────────────────────────────────────────────────

@dataclass
class AssetSource:
    """Configuration for an asset source website."""
    name: str
    base_url: str
    license_filter: str  # CSS selector or URL parameter for license filtering
    search_url: str  # URL template for search: {query} placeholder
    download_selector: str  # CSS selector for download links
    file_url_extractor: Optional[str] = None  # Regex to extract direct file URL
    allowed_licenses: List[AssetLicense] = field(default_factory=lambda: [AssetLicense.CC0, AssetLicense.CC_BY])
    rate_limit_ms: int = 1000  # Minimum milliseconds between requests
    max_concurrent: int = 3  # Maximum concurrent requests to this source
    requires_attribution: bool = False  # Whether downloaded assets need attribution


# Pre-configured asset sources
ASSET_SOURCES = {
    "opengameart": AssetSource(
        name="OpenGameArt.org",
        base_url="https://opengameart.org",
        license_filter="CC0,CC-BY",
        search_url="https://opengameart.org/search?q={query}&type=all&license=cc0,by",
        download_selector="a[href*='/download/']",
        file_url_extractor=r"href=\"/download/([^\"]+)\"",
        requires_attribution=True,
        rate_limit_ms=2000,
        max_concurrent=2,
    ),
    "kenney": AssetSource(
        name="Kenney.nl",
        base_url="https://kenney.nl",
        license_filter="free",
        search_url="https://kenney.nl/assets?search={query}",
        download_selector="a[href*='/assets/']",
        requires_attribution=False,
        rate_limit_ms=1500,
        max_concurrent=3,
    ),
    "itch_free": AssetSource(
        name="itch.io (Free Packs)",
        base_url="https://itch.io",
        license_filter="free,cc0,cc-by",
        search_url="https://itch.io/game-assets/free/tag-free?query={query}",
        download_selector="a.game_link",
        requires_attribution=True,
        rate_limit_ms=2500,
        max_concurrent=2,
    ),
    "freesound": AssetSource(
        name="Freesound.org",
        base_url="https://freesound.org",
        license_filter="CC0,CC-BY",
        search_url="https://freesound.org/search/?q={query}&f=license:(CC0 OR CC-BY)",
        download_selector="a.sample_download",
        requires_attribution=True,
        rate_limit_ms=3000,
        max_concurrent=1,
    ),
    "incompetech": AssetSource(
        name="Incompetech (Kevin MacLeod)",
        base_url="https://incompetech.com",
        license_filter="CC-BY",
        search_url="https://incompetech.com/music/royalty-free/?genre={query}",
        download_selector="a[href*='/music/royalty-free/']",
        requires_attribution=True,
        rate_limit_ms=2000,
        max_concurrent=2,
    ),
}


# ── Genre to Asset Mapping ───────────────────────────────────────────────────

GENRE_ASSET_MAPPING: Dict[str, Dict[AssetType, List[str]]] = {
    "mmo": {
        AssetType.SPRITE: ["space ship", "spaceship", "star", "planet", "asteroid", "nebula", "ui icon"],
        AssetType.MODEL: ["spaceship 3d", "space station 3d", "planet 3d"],
        AssetType.SFX: ["laser", "explosion", "warp", "engine", "alarm", "click", "hover"],
        AssetType.MUSIC: ["space ambient", "sci-fi", "epic", "orchestral", "combat theme"],
        AssetType.UI: ["button", "panel", "hud", "minimap", "health bar", "progress bar"],
        AssetType.FONT: ["sci-fi font", "digital font", "futuristic font"],
    },
    "rpg": {
        AssetType.SPRITE: ["character", "monster", "tile", "forest", "dungeon", "castle", "weapon", "armor"],
        AssetType.MODEL: ["character 3d", "monster 3d", "tree 3d", "building 3d"],
        AssetType.SFX: ["footstep", "sword", "magic", "heal", "hurt", "death", "chest open"],
        AssetType.MUSIC: ["fantasy", "medieval", "adventure", "mystery", "battle theme"],
        AssetType.UI: ["inventory", "dialog box", "health bar", "mana bar", "map"],
        AssetType.FONT: ["medieval font", "fantasy font", "handwritten font"],
    },
    "fps": {
        AssetType.SPRITE: ["gun", "bullet", "crosshair", "health pack", "ammo", "hud element"],
        AssetType.MODEL: ["gun 3d", "character 3d", "level prop 3d"],
        AssetType.SFX: ["gunshot", "reload", "footstep", "impact", "ricochet", "explosion"],
        AssetType.MUSIC: ["action", "tense", "combat", "victory", "defeat"],
        AssetType.UI: ["crosshair", "ammo counter", "health bar", "minimap", "kill feed"],
    },
    "platformer": {
        AssetType.SPRITE: ["platform", "tile", "coin", "enemy", "powerup", "background", "character"],
        AssetType.SFX: ["jump", "coin collect", "enemy kill", "powerup", "death", "checkpoint"],
        AssetType.MUSIC: ["upbeat", "happy", "adventure", "retro", "chiptune"],
        AssetType.UI: ["score display", "lives counter", "timer", "pause menu"],
    },
    "puzzle": {
        AssetType.SPRITE: ["puzzle piece", "tile", "background", "ui element", "button", "icon"],
        AssetType.SFX: ["click", "select", "match", "win", "lose", "rotate"],
        AssetType.MUSIC: ["calm", "relaxing", "ambient", "puzzle theme"],
        AssetType.UI: ["grid", "score", "timer", "hint button", "reset button"],
    },
    "strategy": {
        AssetType.SPRITE: ["unit", "building", "terrain", "resource", "projectile", "minimap"],
        AssetType.MODEL: ["unit 3d", "building 3d", "terrain 3d"],
        AssetType.SFX: ["unit select", "command", "attack", "build", "resource collect"],
        AssetType.MUSIC: ["strategic", "epic", "military", "peaceful", "battle theme"],
        AssetType.UI: ["minimap", "unit info", "resource counter", "build menu"],
    },
    "racing": {
        AssetType.SPRITE: ["car", "track", "obstacle", "road", "ui element", "speedometer"],
        AssetType.MODEL: ["car 3d", "track 3d", "obstacle 3d"],
        AssetType.SFX: ["engine", "tire screech", "crash", "boost", "finish line"],
        AssetType.MUSIC: ["fast", "energetic", "racing theme", "upbeat"],
        AssetType.UI: ["speedometer", "lap counter", "position", "minimap"],
    },
    "horror": {
        AssetType.SPRITE: ["monster", "ghost", "dark background", "blood", "weapon", "door"],
        AssetType.SFX: ["scream", "creepy", "door creak", "footstep", "heartbeat", "jump scare"],
        AssetType.MUSIC: ["horror ambient", "tense", "scary", "suspense", "dark"],
        AssetType.UI: ["sanity meter", "inventory", "health bar"],
    },
    "sci-fi": {
        AssetType.SPRITE: ["alien", "spaceship", "laser", "robot", "futuristic ui", "planet"],
        AssetType.MODEL: ["spaceship 3d", "alien 3d", "robot 3d", "space station 3d"],
        AssetType.SFX: ["laser", "teleport", "robot", "alarm", "computer beep"],
        AssetType.MUSIC: ["sci-fi", "futuristic", "space", "electronic", "synthwave"],
        AssetType.UI: ["holographic", "futuristic", "high-tech", "scanner"],
        AssetType.FONT: ["digital font", "futuristic font", "sci-fi font"],
    },
    "fantasy": {
        AssetType.SPRITE: ["dragon", "knight", "castle", "forest", "magic", "sword", "shield"],
        AssetType.MODEL: ["dragon 3d", "knight 3d", "castle 3d", "creature 3d"],
        AssetType.SFX: ["magic spell", "sword clash", "dragon roar", "heal", "teleport"],
        AssetType.MUSIC: ["fantasy", "medieval", "orchestral", "mystical", "adventure"],
        AssetType.UI: ["parchment", "wooden", "medieval", "rune"],
        AssetType.FONT: ["medieval font", "calligraphy", "old english"],
    },
}


# Default mapping for unknown genres
DEFAULT_ASSET_MAPPING: Dict[AssetType, List[str]] = {
    AssetType.SPRITE: ["sprite", "game asset", "2d graphic"],
    AssetType.MODEL: ["3d model", "game model"],
    AssetType.SFX: ["sound effect", "game sfx"],
    AssetType.MUSIC: ["game music", "background music"],
    AssetType.UI: ["ui element", "menu", "button"],
    AssetType.FONT: ["game font", "pixel font"],
}


# ── Asset Result ─────────────────────────────────────────────────────────────

@dataclass
class AssetResult:
    """Result of a single asset download."""
    id: str
    filename: str
    asset_type: AssetType
    source: str
    source_url: str
    license: AssetLicense
    file_path: str  # Local path where file was saved
    file_size: int = 0
    requires_attribution: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "filename": self.filename,
            "asset_type": self.asset_type.value,
            "source": self.source,
            "source_url": self.source_url,
            "license": self.license.value,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "requires_attribution": self.requires_attribution,
            "metadata": self.metadata,
        }


@dataclass
class AssetFetchResult:
    """Result of fetching assets for a game."""
    job_id: str
    game_title: str
    assets: List[AssetResult] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    total_fetched: int = 0
    total_failed: int = 0
    cache_hits: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "game_title": self.game_title,
            "assets": [a.to_dict() for a in self.assets],
            "errors": self.errors,
            "total_fetched": self.total_fetched,
            "total_failed": self.total_failed,
            "cache_hits": self.cache_hits,
        }


@dataclass
class AssetSearchQuery:
    """Query for searching assets."""
    query: str
    asset_type: AssetType
    source: str
    max_results: int = 5
    license_filter: Optional[str] = None


# ── Asset Router ─────────────────────────────────────────────────────────────

class AssetRouter:
    """
    Phase C1: Asset Acquisition Router

    Maps genre/platform to asset search terms and dispatches to Node.js agent
    for downloading free, correctly-licensed assets.
    """

    def __init__(
        self,
        agent_url: Optional[str] = None,
        cache_dir: str = "/tmp/prosper/asset_cache",
        max_assets_per_type: int = 5,
        timeout_seconds: int = 60,
    ):
        self.agent_url = agent_url or os.getenv("AGENT_URL", "http://localhost:3001")
        self.cache_dir = cache_dir
        self.max_assets_per_type = max_assets_per_type
        self.timeout_seconds = timeout_seconds
        self._rate_limit_tracker: Dict[str, float] = {}
        self._cache: Dict[str, List[AssetResult]] = {}

        # Ensure cache directory exists
        os.makedirs(self.cache_dir, exist_ok=True)

    def get_search_queries(
        self,
        spec: GDDBuildSpec,
        asset_types: Optional[List[AssetType]] = None,
    ) -> List[AssetSearchQuery]:
        """
        Generate asset search queries based on GDD spec.

        Args:
            spec: GDDBuildSpec with genre and platform info
            asset_types: Optional list of asset types to fetch (default: all)

        Returns:
            List of AssetSearchQuery objects
        """
        genre = getattr(spec, 'genre', '').lower()
        platform = getattr(spec, 'platform', '').lower()
        title = getattr(spec, 'title', 'game')

        # Get asset mapping for genre
        asset_mapping = GENRE_ASSET_MAPPING.get(genre, DEFAULT_ASSET_MAPPING)

        # Default to all asset types
        if asset_types is None:
            asset_types = list(AssetType)

        queries = []

        for asset_type in asset_types:
            # Get search terms for this asset type and genre
            search_terms = asset_mapping.get(asset_type, [])

            # Add platform-specific terms
            if platform:
                platform_terms = {
                    "godot": ["godot", "gdscript"],
                    "roblox": ["roblox", "luau", "rbxl"],
                    "phaser": ["phaser", "javascript", "html5"],
                    "pygame": ["pygame", "python"],
                    "unity": ["unity", "c#", "unity3d"],
                }.get(platform, [])
                search_terms.extend(platform_terms)

            # Add game title as a search term
            search_terms.append(title)

            # Create queries for each source
            for source_name, source_config in ASSET_SOURCES.items():
                # Only search sources that support this asset type
                if self._source_supports_type(source_config, asset_type):
                    for term in search_terms[:3]:  # Limit to 3 terms per source
                        queries.append(AssetSearchQuery(
                            query=term,
                            asset_type=asset_type,
                            source=source_name,
                            max_results=self.max_assets_per_type,
                            license_filter=source_config.license_filter,
                        ))

        return queries

    def _source_supports_type(self, source: AssetSource, asset_type: AssetType) -> bool:
        """Check if a source supports a specific asset type."""
        type_mapping = {
            AssetType.SPRITE: ["opengameart", "kenney", "itch_free"],
            AssetType.MODEL: ["opengameart", "kenney", "itch_free"],
            AssetType.TEXTURE: ["opengameart", "kenney", "itch_free"],
            AssetType.SFX: ["freesound", "kenney", "opengameart", "itch_free"],
            AssetType.MUSIC: ["incompetech", "freesound", "opengameart", "kenney"],
            AssetType.UI: ["kenney", "opengameart", "itch_free"],
            AssetType.FONT: ["opengameart", "kenney", "itch_free"],
        }
        return source.name.lower() in type_mapping.get(asset_type, [])

    async def fetch_assets(
        self,
        spec: GDDBuildSpec,
        job_id: str = "",
        asset_types: Optional[List[AssetType]] = None,
        use_cache: bool = True,
    ) -> AssetFetchResult:
        """
        Phase C1-C2: Fetch assets for a game based on GDD spec.

        Dispatches to Node.js agent service to browse and download assets.

        Args:
            spec: GDDBuildSpec with genre and platform
            job_id: Unique job identifier
            asset_types: Optional list of asset types to fetch
            use_cache: Whether to use cached results

        Returns:
            AssetFetchResult with all downloaded assets
        """
        game_title = getattr(spec, 'title', 'game')
        result = AssetFetchResult(
            job_id=job_id,
            game_title=game_title,
        )

        # Generate search queries
        queries = self.get_search_queries(spec, asset_types)

        # Check cache first
        cache_key = self._get_cache_key(spec, asset_types)
        if use_cache and cache_key in self._cache:
            result.assets = self._cache[cache_key]
            result.cache_hits = len(result.assets)
            result.total_fetched = len(result.assets)
            return result

        # Dispatch to Node.js agent
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                for query in queries:
                    # Rate limiting
                    await self._enforce_rate_limit(query.source)

                    try:
                        # Call agent to search and download
                        agent_result = await self._call_agent(client, query)

                        if agent_result and agent_result.get("success"):
                            assets = self._parse_agent_result(agent_result, query)
                            result.assets.extend(assets)
                            result.total_fetched += len(assets)
                        else:
                            error = agent_result.get("error", "Unknown error")
                            result.errors.append(f"{query.source}: {error}")
                            result.total_failed += 1

                    except Exception as e:
                        result.errors.append(f"{query.source}: {str(e)}")
                        result.total_failed += 1

        except Exception as e:
            result.errors.append(f"Agent connection failed: {str(e)}")

        # Cache results
        if result.assets:
            self._cache[cache_key] = result.assets

        return result

    def _get_cache_key(
        self,
        spec: GDDBuildSpec,
        asset_types: Optional[List[AssetType]] = None,
    ) -> str:
        """Generate a cache key for the given spec and asset types."""
        genre = getattr(spec, 'genre', '')
        platform = getattr(spec, 'platform', '')
        types_str = ",".join(t.value for t in (asset_types or []))
        return f"{genre}:{platform}:{types_str}"

    async def _enforce_rate_limit(self, source_name: str):
        """Enforce rate limiting for a specific source."""
        source = ASSET_SOURCES.get(source_name)
        if not source:
            return

        last_request = self._rate_limit_tracker.get(source_name, 0)
        elapsed = (asyncio.get_event_loop().time() - last_request) * 1000

        if elapsed < source.rate_limit_ms:
            await asyncio.sleep((source.rate_limit_ms - elapsed) / 1000)

        self._rate_limit_tracker[source_name] = asyncio.get_event_loop().time()

    async def _call_agent(
        self,
        client: httpx.AsyncClient,
        query: AssetSearchQuery,
    ) -> Dict[str, Any]:
        """Call the Node.js agent to search and download assets."""
        source = ASSET_SOURCES[query.source]

        # Build search URL
        search_url = query.source_url.format(query=query.query)

        payload = {
            "action": "asset_search_and_download",
            "source": query.source,
            "url": search_url,
            "query": query.query,
            "asset_type": query.asset_type.value,
            "license_filter": query.license_filter,
            "max_results": query.max_results,
            "download_dir": self.cache_dir,
            "allowed_licenses": [l.value for l in source.allowed_licenses],
        }

        try:
            response = await client.post(
                f"{self.agent_url}/agent/task",
                json=payload,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            return {"success": False, "error": f"HTTP {e.response.status_code}: {e.response.text}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _parse_agent_result(
        self,
        result: Dict[str, Any],
        query: AssetSearchQuery,
    ) -> List[AssetResult]:
        """Parse agent result into AssetResult objects."""
        assets = []
        source = ASSET_SOURCES[query.source]
        downloaded_files = result.get("downloaded_files", [])

        for i, file_info in enumerate(downloaded_files):
            asset = AssetResult(
                id=f"{query.source}-{query.asset_type.value}-{i}",
                filename=file_info.get("filename", "unknown"),
                asset_type=query.asset_type,
                source=query.source,
                source_url=file_info.get("url", ""),
                license=AssetLicense(file_info.get("license", "Unknown")),
                file_path=file_info.get("local_path", ""),
                file_size=file_info.get("size", 0),
                requires_attribution=source.requires_attribution,
                metadata={
                    "query": query.query,
                    "downloaded_at": file_info.get("downloaded_at"),
                },
            )
            assets.append(asset)

        return assets

    def validate_license(self, license_str: str) -> Tuple[bool, AssetLicense]:
        """
        Validate that a license string is in the allowed list.

        Args:
            license_str: License string from the source

        Returns:
            Tuple of (is_allowed, normalized_license)
        """
        license_upper = license_str.upper().replace(" ", "_").replace("-", "_")

        # Map common variations
        license_map = {
            "CC0": AssetLicense.CC0,
            "CC_0": AssetLicense.CC0,
            "PUBLIC_DOMAIN": AssetLicense.CC0,
            "CC_BY": AssetLicense.CC_BY,
            "CC-BY": AssetLicense.CC_BY,
            "CREATIVE_COMMONS_ATTRIBUTION": AssetLicense.CC_BY,
            "CC_BY_SA": AssetLicense.CC_BY_SA,
            "MIT": AssetLicense.MIT,
            "FREE": AssetLicense.FREE_COMMERCIAL,
            "FREE_FOR_COMMERCIAL_USE": AssetLicense.FREE_COMMERCIAL,
        }

        normalized = license_map.get(license_upper, AssetLicense.UNKNOWN)
        return normalized in ALLOWED_LICENSES, normalized

    def generate_licenses_file(
        self,
        assets: List[AssetResult],
        output_path: str,
    ) -> str:
        """
        Generate a LICENSES.md file listing all assets with their licenses.

        Args:
            assets: List of downloaded assets
            output_path: Path to save the LICENSES.md file

        Returns:
            Path to the generated file
        """
        lines = [
            "# Asset Licenses",
            "",
            "This file lists all third-party assets used in this game and their licenses.",
            "",
            "## Attribution Requirements",
            "",
        ]

        # Group by license type
        by_license: Dict[str, List[AssetResult]] = {}
        for asset in assets:
            license_key = asset.license.value
            if license_key not in by_license:
                by_license[license_key] = []
            by_license[license_key].append(asset)

        for license_key, license_assets in by_license.items():
            lines.append(f"### {license_key}")
            lines.append("")

            if license_key == AssetLicense.CC_BY.value:
                lines.append("Assets under CC-BY license require attribution:")
                lines.append("")
                lines.append("- Include the author's name")
                lines.append("- Include the title of the work")
                lines.append("- Include a link to the original source")
                lines.append("")

            for asset in license_assets:
                lines.append(f"**{asset.filename}**")
                lines.append(f"- Source: [{asset.source}]({asset.source_url})")
                lines.append(f"- Author: {asset.metadata.get('author', 'Unknown')}")
                lines.append(f"- License: {asset.license.value}")
                lines.append("")

        lines.extend([
            "## License Summary",
            "",
            f"- Total assets: {len(assets)}",
            f"- CC0 (no attribution): {len(by_license.get(AssetLicense.CC0.value, []))}",
            f"- CC-BY (attribution required): {len(by_license.get(AssetLicense.CC_BY.value, []))}",
            f"- MIT: {len(by_license.get(AssetLicense.MIT.value, []))}",
            f"- Free for Commercial Use: {len(by_license.get(AssetLicense.FREE_COMMERCIAL.value, []))}",
            "",
            "---",
            "This file was generated by Prosper's Asset Acquisition Router.",
        ])

        content = "\n".join(lines)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return output_path


# ── Singleton Instance ────────────────────────────────────────────────────────

_asset_router: Optional[AssetRouter] = None


def get_asset_router() -> AssetRouter:
    """Get or create the singleton AssetRouter instance."""
    global _asset_router
    if _asset_router is None:
        agent_url = os.getenv("AGENT_URL", "http://localhost:3001")
        cache_dir = os.getenv("PROSPER_ASSET_CACHE", "/tmp/prosper/asset_cache")
        _asset_router = AssetRouter(agent_url=agent_url, cache_dir=cache_dir)
    return _asset_router


# ── Convenience Functions ────────────────────────────────────────────────────

async def fetch_assets_for_spec(
    spec: GDDBuildSpec,
    job_id: str = "",
    asset_types: Optional[List[AssetType]] = None,
) -> AssetFetchResult:
    """
    Convenience function to fetch assets for a GDD spec.

    Args:
        spec: GDDBuildSpec
        job_id: Job identifier
        asset_types: Optional list of asset types

    Returns:
        AssetFetchResult with all downloaded assets
    """
    router = get_asset_router()
    return await router.fetch_assets(spec, job_id, asset_types)


def get_asset_search_queries(
    spec: GDDBuildSpec,
    asset_types: Optional[List[AssetType]] = None,
) -> List[AssetSearchQuery]:
    """
    Convenience function to get asset search queries for a spec.

    Args:
        spec: GDDBuildSpec
        asset_types: Optional list of asset types

    Returns:
        List of AssetSearchQuery objects
    """
    router = get_asset_router()
    return router.get_search_queries(spec, asset_types)
