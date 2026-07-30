"""
Conductor Conflict Check — detects entity ID collisions, asset path conflicts,
and system API conflicts across generated game subsystems.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from pathlib import Path
import json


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


class ConflictChecker:
    """
    Checks for conflicts in generated game subsystems before stitching.

    Detects:
    - Entity ID collisions across zones (e.g., "enemy_goblin" in zone_1 and zone_3 with different stats)
    - Asset path collisions (e.g., res://art/goblin.png used for two different enemies)
    - System API conflicts (two "inventory" systems with different APIs)
    - Duplicate zone entities
    - Duplicate system names
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.auto_resolve = self.config.get("auto_resolve", False)

    def check_all(self, spec: "GDDBuildSpec", generated_artifacts: Dict[str, Any]) -> ConflictReport:
        """Run all conflict checks on generated artifacts."""
        conflicts = []

        # Check entity ID collisions
        conflicts.extend(self._check_entity_id_collisions(generated_artifacts))

        # Check asset path collisions
        conflicts.extend(self._check_asset_path_collisions(generated_artifacts))

        # Check system API conflicts
        conflicts.extend(self._check_system_api_conflicts(generated_artifacts))

        # Check duplicate zone entities
        conflicts.extend(self._check_duplicate_zone_entities(generated_artifacts))

        # Check duplicate system names
        conflicts.extend(self._check_duplicate_system_names(generated_artifacts))

        return ConflictReport(conflicts=conflicts)

    def _check_entity_id_collisions(self, artifacts: Dict[str, Any]) -> List[Conflict]:
        """Check for duplicate entity IDs with different definitions across zones."""
        conflicts = []
        entity_registry: Dict[str, Dict[str, Any]] = {}

        # Collect entities from all zones
        godot_files = artifacts.get("godot", {})
        for file_path, content in godot_files.items():
            if not file_path.endswith((".tscn", ".gd")):
                continue

            # Parse entity IDs from Godot scenes/scripts
            entities = self._extract_entities_from_godot(content)
            for entity in entities:
                entity_id = entity.get("id")
                zone = entity.get("zone", "unknown")
                if entity_id:
                    if entity_id not in entity_registry:
                        entity_registry[entity_id] = {"first": entity, "zones": [zone]}
                    else:
                        existing = entity_registry[entity_id]["first"]
                        # Check if definitions differ
                        if self._entities_differ(existing, entity):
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

    def _check_asset_path_collisions(self, artifacts: Dict[str, Any]) -> List[Conflict]:
        """Check for same asset path used for different purposes."""
        conflicts = []
        asset_paths: Dict[str, List[Dict[str, Any]]] = {}

        # Check Godot project for asset references
        godot_files = artifacts.get("godot", {})
        for file_path, content in godot_files.items():
            if not file_path.endswith((".tscn", ".gd", ".tres")):
                continue

            # Extract asset paths (res:// paths)
            import re
            asset_refs = re.findall(r'res://[^\s"\']+', content)
            for asset_path in asset_refs:
                if asset_path not in asset_paths:
                    asset_paths[asset_path] = []
                asset_paths[asset_path].append({
                    "file": file_path,
                    "context": self._get_context_around(content, asset_path)
                })

        # Find collisions
        for asset_path, usages in asset_paths.items():
            if len(usages) > 1:
                # Check if used for different entity types
                contexts = [u["context"] for u in usages]
                if len(set(contexts)) > 1:
                    conflicts.append(Conflict(
                        type=ConflictType.ASSET_PATH_COLLISION,
                        severity=ConflictSeverity.WARNING,
                        message=f"Asset path '{asset_path}' used in multiple contexts",
                        file=usages[0]["file"],
                        details={
                            "asset_path": asset_path,
                            "usages": usages
                        }
                    ))

        return conflicts

    def _check_system_api_conflicts(self, artifacts: Dict[str, Any]) -> List[Conflict]:
        """Check for duplicate system names with different APIs."""
        conflicts = []
        systems: Dict[str, List[Dict[str, Any]]] = {}

        # Collect systems from backend, godot, etc.
        backend = artifacts.get("backend", {})
        if isinstance(backend, dict):
            for file_path, content in backend.items():
                if file_path.endswith(".py"):
                    systems_found = self._extract_systems_from_python(content)
                    for sys in systems_found:
                        name = sys.get("name", "unknown")
                        if name not in systems:
                            systems[name] = []
                        systems[name].append({"file": file_path, "api": sys.get("api", {})})

        godot_files = artifacts.get("godot", {})
        for file_path, content in godot_files.items():
            if file_path.endswith(".gd"):
                systems_found = self._extract_systems_from_gdscript(content)
                for sys in systems_found:
                    name = sys.get("name", "unknown")
                    if name not in systems:
                        systems[name] = []
                    systems[name].append({"file": file_path, "api": sys.get("api", {})})

        # Check for conflicts
        for name, instances in systems.items():
            if len(instances) > 1:
                # Compare APIs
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

    def _check_duplicate_zone_entities(self, artifacts: Dict[str, Any]) -> List[Conflict]:
        """Check for duplicate entities within the same zone."""
        conflicts = []

        godot_files = artifacts.get("godot", {})
        for file_path, content in godot_files.items():
            if not file_path.endswith(".tscn"):
                continue

            entities = self._extract_entities_from_godot(content)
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

    def _check_duplicate_system_names(self, artifacts: Dict[str, Any]) -> List[Conflict]:
        """Check for duplicate system names across all generated code."""
        conflicts = []
        system_names: Dict[str, List[str]] = {}

        # Check all generated files for system/class definitions
        for category, files in artifacts.items():
            if not isinstance(files, dict):
                continue
            for file_path, content in files.items():
                if file_path.endswith((".py", ".gd", ".ts", ".tsx")):
                    names = self._extract_system_names(content, file_path)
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

    def _extract_entities_from_godot(self, content: str) -> List[Dict[str, Any]]:
        """Extract entity definitions from Godot scene/script content."""
        entities = []
        import re

        # Look for entity_id or name properties in scenes
        entity_pattern = r'(?:entity_id|name)\s*=\s*["\']([^"\']+)["\']'
        for match in re.finditer(entity_pattern, content):
            entities.append({"id": match.group(1), "zone": "unknown"})

        # Look for class_name in GDScript
        class_pattern = r'class_name\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            entities.append({"id": match.group(1), "zone": "script"})

        return entities

    def _entities_differ(self, e1: Dict[str, Any], e2: Dict[str, Any]) -> bool:
        """Compare two entity definitions for meaningful differences."""
        # Simple comparison - in practice would be more sophisticated
        return str(e1) != str(e2)

    def _get_context_around(self, content: str, target: str, window: int = 100) -> str:
        """Get context around a target string in content."""
        idx = content.find(target)
        if idx == -1:
            return ""
        start = max(0, idx - window)
        end = min(len(content), idx + len(target) + window)
        return content[start:end]

    def _extract_systems_from_python(self, content: str) -> List[Dict[str, Any]]:
        """Extract system class definitions from Python code."""
        systems = []
        import re

        # Look for class definitions that might be systems
        class_pattern = r'class\s+(\w+System)\s*\('
        for match in re.finditer(class_pattern, content):
            class_name = match.group(1)
            # Extract method signatures as API
            api = self._extract_python_api(content, match.start())
            systems.append({"name": class_name, "api": api})

        return systems

    def _extract_systems_from_gdscript(self, content: str) -> List[Dict[str, Any]]:
        """Extract system definitions from GDScript."""
        systems = []
        import re

        # Look for class_name
        class_pattern = r'class_name\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            class_name = match.group(1)
            if "System" in class_name or "Manager" in class_name:
                api = self._extract_gdscript_api(content, match.start())
                systems.append({"name": class_name, "api": api})

        return systems

    def _extract_python_api(self, content: str, class_start: int) -> Dict[str, Any]:
        """Extract public method signatures from a Python class."""
        api = {"methods": []}
        import re

        # Find class end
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

    def _extract_gdscript_api(self, content: str, class_start: int) -> Dict[str, Any]:
        """Extract public method signatures from GDScript class."""
        api = {"methods": []}
        import re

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

    def _extract_system_names(self, content: str, file_path: str) -> List[str]:
        """Extract system/class names from a file."""
        names = []
        import re

        if file_path.endswith(".py"):
            for match in re.finditer(r'class\s+(\w+)', content):
                names.append(match.group(1))
        elif file_path.endswith(".gd"):
            for match in re.finditer(r'class_name\s+(\w+)', content):
                names.append(match.group(1))

        return names


def check_conflicts(spec: "GDDBuildSpec", generated_artifacts: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> ConflictReport:
    """Convenience function to run conflict checks."""
    checker = ConflictChecker(config)
    return checker.check_all(spec, generated_artifacts)