"""
Contract Extractor — CC3 Phase 3
=================================
Mechanical contract extraction from built unit files.
No LLM creativity — pure parsing of source code to extract public interfaces.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Optional, Dict, List

from .models import Unit, Contract, ContractKind


@dataclass
class UnitContract:
    """Container for all contracts extracted from a single unit."""
    unit_id: str
    domain: str

    # General contracts
    functions: List[Dict] = None
    endpoints: List[Dict] = None
    db_schema: List[Dict] = None

    # Roblox-specific
    remote_events: List[str] = None
    datastore_keys: List[str] = None
    module_exports: List[str] = None

    # Open world-specific
    chunk_interface: Optional[Dict] = None

    # Asset-specific
    asset_manifest: Optional[Dict] = None

    def __init__(self, unit_id: str, domain: str):
        self.unit_id = unit_id
        self.domain = domain
        self.functions = []
        self.endpoints = []
        self.db_schema = []
        self.remote_events = []
        self.datastore_keys = []
        self.module_exports = []
        self.chunk_interface = None
        self.asset_manifest = None


class ContractExtractor:
    """Mechanical contract extractor — no LLM, pure parsing."""

    def __init__(self, registry: 'ContractRegistry'):
        self.registry = registry

    def extract_contract(self, unit: Unit, source_files: Dict[str, str]) -> UnitContract:
        """
        Extract public interface from a unit's source files.
        Returns UnitContract containing all extracted interface elements.
        """
        contract = UnitContract(unit_id=unit.id, domain=getattr(unit, 'domain', 'generic'))

        for path, source in source_files.items():
            if hasattr(unit, 'platform') and unit.platform == "roblox":
                self._extract_roblox_contracts(contract, source)
            elif path.endswith(".py"):
                self._extract_python_contracts(contract, source)
            elif path.endswith(".js") or path.endswith(".ts"):
                self._extract_js_contracts(contract, source)

            # Asset manifest variant (for asset units)
            if hasattr(unit, 'domain') and unit.domain == "assets":
                contract.asset_manifest = self._extract_asset_manifest(source)

            # Open world chunk interface
            if hasattr(unit, 'domain') and unit.domain == "open_world_chunks":
                contract.chunk_interface = self._extract_chunk_interface(source)

        # Register contracts in registry
        self._register_contracts(unit, contract)

        return contract

    def _extract_roblox_contracts(self, contract: UnitContract, source: str):
        """Extract Roblox-specific contracts from Luau source."""
        # RemoteEvents (BindableEvent declarations)
        for match in re.finditer(r'local\s+(\w+)\s*=\s*Instance\.new\s*\(\s*["\']BindableEvent["\']\s*\)', source):
            contract.remote_events.append(match.group(1))

        # DataStore keys
        for match in re.finditer(r'DataStore\s*:\s*GetDataStore\s*\(\s*["\']([^"\']+)["\']\s*\)', source):
            contract.datastore_keys.append(match.group(1))

        # Module exports
        for match in re.finditer(r'return\s+\{([^}]+)\}', source):
            exports = match.group(1)
            for export in exports.split(','):
                export = export.strip()
                if export:
                    contract.module_exports.append(export.split('=')[0].strip())

    def _extract_python_contracts(self, contract: UnitContract, source: str):
        """Extract contracts from Python source."""
        # Function signatures
        for match in re.finditer(r'def\s+(\w+)\s*\(([^)]*)\)\s*:', source):
            func_name = match.group(1)
            params = match.group(2)
            contract.functions.append({
                'name': func_name,
                'params': params,
                'source': 'python'
            })

        # FastAPI endpoints
        for match in re.finditer(r'@app\.(get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']\s*\)', source):
            method = match.group(1).upper()
            path = match.group(2)
            # Find the function name after the decorator
            func_match = re.search(r'def\s+(\w+)', source[match.end():])
            if func_match:
                contract.endpoints.append({
                    'method': method,
                    'path': path,
                    'function': func_match.group(1)
                })

        # SQLAlchemy tables
        for match in re.finditer(r'class\s+(\w+)\([^)]*Base[^)]*\):', source):
            table_name = match.group(1)
            contract.db_schema.append({
                'table_name': table_name,
                'source': 'sqlalchemy'
            })

    def _extract_js_contracts(self, contract: UnitContract, source: str):
        """Extract contracts from JavaScript/TypeScript source."""
        # Function exports
        for match in re.finditer(r'export\s+(?:const|function|class)\s+(\w+)', source):
            contract.functions.append({
                'name': match.group(1),
                'source': 'javascript'
            })

        # Express.js endpoints
        for match in re.finditer(r'app\.(get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']', source):
            method = match.group(1).upper()
            path = match.group(2)
            contract.endpoints.append({
                'method': method,
                'path': path,
                'source': 'express'
            })

    def _extract_asset_manifest(self, source: str) -> Dict:
        """Extract asset manifest from asset unit source."""
        manifest = {}

        # Look for JSON-like asset declarations
        json_match = re.search(r'\{.*"entity_id".*\}', source, re.DOTALL)
        if json_match:
            import json
            try:
                manifest = json.loads(json_match.group(0))
            except:
                pass

        # Fallback: extract individual fields
        if not manifest:
            entity_id_match = re.search(r'entity_id\s*[=:]\s*["\']([^"\']+)["\']', source)
            if entity_id_match:
                manifest['entity_id'] = entity_id_match.group(1)

            sprite_match = re.search(r'sprite_path\s*[=:]\s*["\']([^"\']+)["\']', source)
            if sprite_match:
                manifest['sprite_path'] = sprite_match.group(1)

            model_match = re.search(r'model_path\s*[=:]\s*["\']([^"\']+)["\']', source)
            if model_match:
                manifest['model_path'] = model_match.group(1)

            audio_match = re.search(r'audio_path\s*[=:]\s*["\']([^"\']+)["\']', source)
            if audio_match:
                manifest['audio_path'] = audio_match.group(1)

        return manifest

    def _extract_chunk_interface(self, source: str) -> Dict:
        """Extract chunk interface from open world chunk loader."""
        interface = {
            'load_fn': 'load_chunk(x, z) -> ChunkData',
            'unload_fn': 'unload_chunk(x, z)'
        }

        # Extract chunk size from comments or constants
        size_match = re.search(r'CHUNK_SIZE(?:_M)?\s*[=:]\s*(\d+)', source)
        if size_match:
            interface['chunk_size_m'] = int(size_match.group(1))

        return interface

    def _register_contracts(self, unit: Unit, contract: UnitContract):
        """Register extracted contracts in the registry."""
        # Register endpoints as OpenAPI contracts
        for endpoint in contract.endpoints:
            openapi_spec = self._generate_openapi_spec(endpoint)
            self.registry.write(Contract(
                id=f"{unit.id}_endpoint_{endpoint['function']}",
                kind=ContractKind.OPENAPI,
                owner_unit=unit.id,
                version=1,
                body=openapi_spec
            ))

        # Register Roblox remote events
        for event in contract.remote_events:
            self.registry.write(Contract(
                id=f"{unit.id}_remote_{event}",
                kind=ContractKind.TYPES,
                owner_unit=unit.id,
                version=1,
                body=f"RemoteEvent {event}"
            ))

        # Register asset manifests
        if contract.asset_manifest:
            import json
            self.registry.write(Contract(
                id=f"{unit.id}_asset_manifest",
                kind=ContractKind.JSONSCHEMA,
                owner_unit=unit.id,
                version=1,
                body=json.dumps(contract.asset_manifest, indent=2)
            ))

    def _generate_openapi_spec(self, endpoint: Dict) -> str:
        """Generate minimal OpenAPI spec for an endpoint."""
        return f"""
openapi: 3.0.0
paths:
  {endpoint['path']}:
    {endpoint['method'].lower()}:
      responses:
        '200':
          description: Success
"""
