"""
Conductor Conflict Check — detects entity ID collisions, asset path conflicts,
and system API conflicts across generated game subsystems.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import re
import logging

from core.gdd_parser import GDDBuildSpec

logger = logging.getLogger("prosper.conflict_check")


class ConflictSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ConflictType(str, Enum):
    ENTITY_ID_COLLISION = "entity_id_collision"
    ASSET_PATH_COLLISION = "asset_path_collision"
    SYSTEM_API_CONFLICT = "system_api_conflict"
    DUPLICATE_ZONE_ENTITY = "duplicate_zone_entity"
    DUPLICATE_SYSTEM_NAME = "duplicate_system_name"


@dataclass
class Conflict:
    type: ConflictType
    severity: ConflictSeverity
    message: str
    file: Optional[str] = None
    line: Optional[int] = None
    details: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "severity": self.severity.value,
            "message": self.message,
            "file": self.file,
            "line": self.line,
            "details": self.details or {}
        }


@dataclass
class ConflictReport:
    conflicts: List[Conflict]
    has_errors: bool = False
    has_warnings: bool = False

    def __post_init__(self):
        self.has_errors = any(c.severity == ConflictSeverity.ERROR for c in self.conflicts)
        self.has_warnings = any(c.severity == ConflictSeverity.WARNING for c in self.conflicts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "conflicts": [c.to_dict() for c in self.conflicts],
            "has_errors": self.has_errors,
            "has_warnings": self.has_warnings,
            "total_conflicts": len(self.conflicts)
        }


def run_conflict_checks(spec: GDDBuildSpec, artifacts: Dict[str, Any]) -> ConflictReport:
    """
    Run all conflict checks on generated artifacts.

    Args:
        spec: The GDD build specification
        artifacts: Dict containing generated artifacts:
            - "backend": dict of file_path -> content (Python files)
            - "godot": dict of file_path -> content (Godot .gd, .tscn files)
            - "ui": dict with UI architecture files
            - "assets": AssetFetchResult if available

    Returns:
        ConflictReport with all detected conflicts
    """
    conflicts = []

    # 1. Check entity ID collisions across zones
    conflicts.extend(_check_entity_id_collisions(artifacts))

    # 2. Check asset path collisions
    conflicts.extend(_check_asset_path_collisions(artifacts))

    # 3. Check system API conflicts
    conflicts.extend(_check_system_api_conflicts(artifacts))

    # 4. Check duplicate zone entities
    conflicts.extend(_check_duplicate_zone_entities(artifacts))

    # 5. Check duplicate system names
    conflicts.extend(_check_duplicate_system_names(artifacts))

    return ConflictReport(conflicts=conflicts)


def _check_entity_id_collisions(artifacts: Dict[str, Any]) -> List[Conflict]:
    """Check for duplicate entity IDs with different definitions across zones."""
    conflicts = []

    godot_files = artifacts.get("godot", {})
    if not isinstance(godot_files, dict):
        return conflicts

    entity_registry: Dict[str, Dict[str, Any]] = {}

    for file_path, content in godot_files.items():
        if not isinstance(content, str):
            continue
        if not file_path.endswith((".tscn", ".gd")):
            continue

        entities = _extract_entities_from_godot(content)
        for entity in entities:
            entity_id = entity.get("id")
            zone = entity.get("zone", "unknown")
            if entity_id:
                if entity_id not in entity_registry:
                    entity_registry[entity_id] = {
                        "first": entity,
                        "zones": [zone],
                        "file": file_path
                    }
                else:
                    existing = entity_registry[entity_id]["first"]
                    if _entities_differ(existing, entity):
                        conflicts.append(Conflict(
                            type=ConflictType.ENTITY_ID_COLLISION,
                            severity=ConflictSeverity.ERROR,
                            message=f"Entity ID '{entity_id}' defined differently in zone '{zone}' vs '{entity_registry[entity_id]['zones'][0]}'",
                            file=file_path,
                            details={
                                "entity_id": entity_id,
                                "zones": entity_registry[entity_id]["zones"] + [zone],
                                "first_definition": existing,
                                "conflicting_definition": entity
                            }
                        ))
                    entity_registry[entity_id]["zones"].append(zone)

    return conflicts


def _check_asset_path_collisions(artifacts: Dict[str, Any]) -> List[Conflict]:
    """Check for same asset path used for different purposes."""
    conflicts = []

    godot_files = artifacts.get("godot", {})
    if not isinstance(godot_files, dict):
        return conflicts

    asset_paths: Dict[str, List[Dict[str, Any]]] = {}

    for file_path, content in godot_files.items():
        if not isinstance(content, str):
            continue
        if not file_path.endswith((".tscn", ".gd", ".tres")):
            continue

        # Extract res:// paths
        asset_refs = re.findall(r'res://[^\s"\']+', content)
        for asset_path in asset_refs:
            if asset_path not in asset_paths:
                asset_paths[asset_path] = []
            # Get context around the reference
            context = _get_context_around(content, asset_path, 80)
            asset_paths[asset_path].append({
                "file": file_path,
                "context": context
            })

    # Find collisions where same asset path used in different contexts
    for asset_path, usages in asset_paths.items():
        if len(usages) > 1:
            contexts = [u["context"] for u in usages]
            # Simple check: if contexts look different (different entity types)
            if len(set(contexts[:50])) > 1:  # Check first 50 chars of context
                conflicts.append(Conflict(
                    type=ConflictType.ASSET_PATH_COLLISION,
                    severity=ConflictSeverity.WARNING,
                    message=f"Asset path '{asset_path}' used in multiple contexts",
                    file=usages[0]["file"],
                    details={
                        "asset_path": asset_path,
                        "usages": usages[:5]  # Limit to first 5
                    }
                ))

    return conflicts


def _check_system_api_conflicts(artifacts: Dict[str, Any]) -> List[Conflict]:
    """Check for duplicate system names with different APIs."""
    conflicts = []

    systems: Dict[str, List[Dict[str, Any]]] = {}

    # Check backend (Python)
    backend = artifacts.get("backend", {})
    if isinstance(backend, dict):
        for file_path, content in backend.items():
            if isinstance(content, str) and file_path.endswith(".py"):
                found_systems = _extract_systems_from_python(content)
                for sys in found_systems:
                    name = sys.get("name", "unknown")
                    if name not in systems:
                        systems[name] = []
                    systems[name].append({"file": file_path, "api": sys.get("api", {})})

    # Check Godot (GDScript)
    godot_files = artifacts.get("godot", {})
    if isinstance(godot_files, dict):
        for file_path, content in godot_files.items():
            if isinstance(content, str) and file_path.endswith(".gd"):
                found_systems = _extract_systems_from_gdscript(content)
                for sys in found_systems:
                    name = sys.get("name", "unknown")
                    if name not in systems:
                        systems[name] = []
                    systems[name].append({"file": file_path, "api": sys.get("api", {})})

    # Check for conflicts
    for name, instances in systems.items():
        if len(instances) > 1:
            first_api = instances[0]["api"]
            for inst in instances[1:]:
                if inst["api"] != first_api:
                    conflicts.append(Conflict(
                        type=ConflictType.SYSTEM_API_CONFLICT,
                        severity=ConflictSeverity.ERROR,
                        message=f"System '{name}' has conflicting APIs in different files",
                        file=inst["file"],
                        details={
                            "system_name": name,
                            "files": [i["file"] for i in instances],
                            "apis": [i["api"] for i in instances]
                        }
                    ))
                    break

    return conflicts


def _check_duplicate_zone_entities(artifacts: Dict[str, Any]) -> List[Conflict]:
    """Check for duplicate entities within the same zone file."""
    conflicts = []

    godot_files = artifacts.get("godot", {})
    if not isinstance(godot_files, dict):
        return conflicts

    for file_path, content in godot_files.items():
        if not isinstance(content, str):
            continue
        if not file_path.endswith(".tscn"):
            continue

        entities = _extract_entities_from_godot(content)
        seen: Set[str] = set()
        for entity in entities:
            entity_id = entity.get("id")
            if entity_id and entity_id in seen:
                conflicts.append(Conflict(
                    type=ConflictType.DUPLICATE_ZONE_ENTITY,
                    severity=ConflictSeverity.WARNING,
                    message=f"Duplicate entity ID '{entity_id}' in zone file",
                    file=file_path,
                    details={"entity_id": entity_id}
                ))
            seen.add(entity_id)

    return conflicts


def _check_duplicate_system_names(artifacts: Dict[str, Any]) -> List[Conflict]:
    """Check for duplicate system/class names across all generated code."""
    conflicts = []

    system_names: Dict[str, List[str]] = {}

    for category, files in artifacts.items():
        if not isinstance(files, dict):
            continue
        for file_path, content in files.items():
            if not isinstance(content, str):
                continue
            if file_path.endswith((".py", ".gd", ".ts", ".tsx")):
                names = _extract_system_names(content, file_path)
                for name in names:
                    if name not in system_names:
                        system_names[name] = []
                    system_names[name].append(file_path)

    for name, files in system_names.items():
        if len(files) > 1:
            conflicts.append(Conflict(
                type=ConflictType.DUPLICATE_SYSTEM_NAME,
                severity=ConflictSeverity.WARNING,
                message=f"System name '{name}' defined in multiple files",
                details={"system_name": name, "files": files}
            ))

    return conflicts


# ── Helper functions ──

def _extract_entities_from_godot(content: str) -> List[Dict[str, Any]]:
    """Extract entity definitions from Godot scene/script content."""
    entities = []

    # Look for entity_id or name properties in scenes
    entity_pattern = r'(?:entity_id|name)\s*=\s*["\']([^"\']+)["\']'
    for match in re.finditer(entity_pattern, content):
        entities.append({"id": match.group(1), "zone": "scene"})

    # Look for class_name in GDScript
    class_pattern = r'class_name\s+(\w+)'
    for match in re.finditer(class_pattern, content):
        entities.append({"id": match.group(1), "zone": "script"})

    return entities


def _entities_differ(e1: Dict[str, Any], e2: Dict[str, Any]) -> bool:
    """Compare two entity definitions for meaningful differences."""
    return str(e1) != str(e2)


def _get_context_around(content: str, target: str, window: int = 100) -> str:
    """Get context around a target string."""
    idx = content.find(target)
    if idx == -1:
        return ""
    start = max(0, idx - window)
    end = min(len(content), idx + len(target) + window)
    return content[start:end]


def _extract_systems_from_python(content: str) -> List[Dict[str, Any]]:
    """Extract system class definitions from Python code."""
    systems = []

    class_pattern = r'class\s+(\w+System)\s*\('
    for match in re.finditer(class_pattern, content):
        class_name = match.group(1)
        # Extract public method signatures as API
        api = _extract_python_api(content, match.start())
        systems.append({"name": class_name, "api": api})

    return systems


def _extract_systems_from_gdscript(content: str) -> List[Dict[str, Any]]:
    """Extract system definitions from GDScript."""
    systems = []

    class_pattern = r'class_name\s+(\w+)'
    for match in re.finditer(class_pattern, content):
        class_name = match.group(1)
        if "System" in class_name or "Manager" in class_name:
            api = _extract_gdscript_api(content, match.start())
            systems.append({"name": class_name, "api": api})

    return systems


def _extract_python_api(content: str, class_start: int) -> Dict[str, Any]:
    """Extract public method signatures from a Python class."""
    api = {"methods": []}
    lines = content[class_start:].split('\n')
    class_indent = None

    for i, line in enumerate(lines):
        if i == 0:
            continue
        if line.strip() and not line.startswith(' ') and not line.startswith('\t'):
            break
        if 'def ' in line and not line.strip().startswith('_'):
            method_match = re.match(r'\s+def\s+(\w+)\((.*?)\)', line)
            if method_match:
                api["methods"].append({
                    "name": method_match.group(1),
                    "params": method_match.group(2)
                })
    return api


def _extract_gdscript_api(content: str, class_start: int) -> Dict[str, Any]:
    """Extract public method signatures from GDScript class."""
    api = {"methods": []}
    lines = content[class_start:].split('\n')

    for line in lines:
        if line.strip().startswith('func ') and not line.strip().startswith('func _'):
            method_match = re.match(r'\s*func\s+(\w+)\((.*?)\)', line)
            if method_match:
                api["methods"].append({
                    "name": method_match.group(1),
                    "params": method_match.group(2)
                })
    return api


def _extract_system_names(content: str, file_path: str) -> List[str]:
    """Extract system/class names from a file."""
    names = []

    if file_path.endswith(".py"):
        for match in re.finditer(r'class\s+(\w+)', content):
            names.append(match.group(1))
    elif file_path.endswith(".gd"):
        for match in re.finditer(r'class_name\s+(\w+)', content):
            names.append(match.group(1))

    return names