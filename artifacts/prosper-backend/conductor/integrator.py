"""
Integrator — CC4 Phase 5 + In-Browser Player
==============================================
Multi-service merge + docker-compose generation + Roblox multi-place merge + Godot/Phaser web export.

Extends the existing single-service merge logic to handle:
1. Multiple services → multi-container docker-compose.yml
2. Cross-service calls wired via ContractRegistry
3. Roblox multi-place: each service → one .rbxlx place + rojo.json
4. Godot web export (HTML5/WASM) for in-browser play
5. Phaser web build serving for in-browser play
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

from conductor.models import Unit, Service, ContractRegistry, UnitContract
from conductor.verify_l3 import verify_l3
from core.godot_generator import generate_godot_project


class Integrator:
    """
    Integrator class for CC4 multi-service merge operations.
    Provides the same functionality as the module-level functions.
    """

    @staticmethod
    def merge_services(services: List[Service], contracts: ContractRegistry) -> 'MergedOutput':
        """Merge N services into deployable output."""
        return merge_services(services, contracts)

    @staticmethod
    def merge_service_systems(units: List[Unit], contracts: ContractRegistry) -> Dict[str, str]:
        """Merge units into a single service tree."""
        return merge_service_systems(units, contracts)


@dataclass
class MergedOutput:
    """Result of multi-service merge."""
    service_trees: Dict[str, Dict[str, str]]  # service_id -> {file_path: content}
    docker_compose: Optional[str] = None
    roblox_places: Optional[Dict[str, str]] = None  # place_name -> .rbxlx content
    rojo_json: Optional[str] = None
    l3_result: Optional[Any] = None  # L3 verification result


def merge_services(
    services: List[Service],
    contracts: ContractRegistry
) -> MergedOutput:
    """
    Merge N services into deployable output.

    Tier 0-1 (single service): returns existing single-tree output (unchanged)
    Tier 2+ (multi-service): returns MergedOutput with:
      - service_trees: one file tree per service
      - docker_compose: multi-container compose file
      - roblox_places + rojo_json: for Roblox multi-place
    """
    # Tier 0-1: single service → existing logic unchanged
    if len(services) == 1:
        tree = merge_service_systems(services[0].systems, contracts)
        return MergedOutput(service_trees={services[0].id: tree})

    # Tier 2+: multi-service merge
    trees = {}
    for svc in services:
        trees[svc.id] = merge_service_systems(svc.systems, contracts)

    # Wire cross-service calls using contracts
    for svc in services:
        for system in svc.systems:
            for dep_id in system.external_dependencies:
                dep_contract = contracts.get(dep_id)
                if dep_contract:
                    inject_cross_service_client(
                        trees[svc.id], system, dep_contract, svc.id
                    )

    # Generate docker-compose
    compose = generate_docker_compose(services, contracts, trees)

    # Generate Roblox multi-place output if Roblox platform
    roblox_places = None
    rojo_json = None
    primary_platform = services[0].systems[0].platform if services[0].systems else "generic"
    if primary_platform.startswith("roblox"):
        roblox_places, rojo_json = generate_roblox_multiplace(services, contracts, trees)

    # Run L3 integration verification for tier 2+ games
    l3_result = None
    if len(services) >= 2:  # Multi-service games only
        ir = {
            "tier": 2,  # Default to tier 2 for multi-service
            "platform": primary_platform,
            "services": [{"id": svc.id} for svc in services],
            "genre": getattr(services[0], "genre", "platformer") if hasattr(services[0], "genre") else "platformer"
        }

        # Convert contracts to dict for L3 verifier
        contracts_dict = {}
        for contract_id in contracts.list_ids():
            contract = contracts.get(contract_id)
            if contract:
                contracts_dict[contract_id] = {
                    "endpoints": contract.endpoints  # Use endpoints instead of body
                }

        # Run L3 verification
        l3_result = verify_l3(ir, compose, contracts_dict)

    return MergedOutput(
        service_trees=trees,
        docker_compose=compose,
        roblox_places=roblox_places,
        rojo_json=rojo_json,
        l3_result=l3_result,  # Include L3 verification result
    )


# ── Godot Web Export (In-Browser Player) ───────────────────────────────────────

def export_godot_web(project_dir: Path, output_dir: Path) -> Dict[str, str]:
    """
    Export a Godot project to HTML5/WASM for in-browser play.

    Runs after native build verification passes, automatically for every Godot project.
    Returns dict of {relative_path: content} for the web export files.

    Requires:
    - Godot 4.x with export templates installed
    - Project has export_presets.cfg with "HTML5" preset

    Called automatically by the conductor pipeline after L3 verification succeeds.
    """
    project_dir = Path(project_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Check for export templates
    godot_version = "4.3.stable"
    template_dir = Path.home() / ".local" / "share" / "godot" / "export_templates" / godot_version
    if not template_dir.exists():
        # Try system location
        template_dir = Path("/usr/share/godot/export_templates") / godot_version

    if not template_dir.exists():
        raise RuntimeError(
            f"Godot export templates not found for version {godot_version}. "
            f"Install templates to {template_dir} or run Godot editor to download them."
        )

    # Run headless export
    export_path = output_dir / "index.html"
    try:
        result = subprocess.run(
            ["godot4", "--headless", "--export-release", "HTML5", str(export_path)],
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Godot web export failed (exit {result.returncode}):\n"
                f"stdout: {result.stdout[-1000:]}\n"
                f"stderr: {result.stderr[-1000:]}"
            )

    except subprocess.TimeoutExpired:
        raise RuntimeError("Godot web export timed out (5 minutes)")
    except FileNotFoundError:
        raise RuntimeError("godot4 not found in PATH. Install Godot 4.x for web export.")

    # Collect exported files
    web_files = {}
    for exported_file in output_dir.rglob("*"):
        if exported_file.is_file():
            rel_path = exported_file.relative_to(output_dir)
            with open(exported_file, "rb") as f:
                web_files[str(rel_path)] = f.read()

    if not web_files:
        raise RuntimeError("Godot web export produced no files")

    # Ensure COOP/COEP headers are set by the server (not in files themselves)
    # Add a .well-known/security.txt or similar marker for the server to detect
    web_files["_headers"] = (
        "/index.html\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "  Cross-Origin-Embedder-Policy: require-corp\n"
        "\n"
        "/*.wasm\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "  Cross-Origin-Embedder-Policy: require-corp\n"
    )

    return web_files


def export_phaser_web(project_dir: Path, output_dir: Path) -> Dict[str, str]:
    """
    Prepare a Phaser project for web serving (Phaser is already web-native).

    For Phaser, the "export" is just ensuring the build output is properly structured
    for static serving. This typically means running `npm run build` if not already done.
    """
    project_dir = Path(project_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Check for package.json
    package_json = project_dir / "package.json"
    if not package_json.exists():
        raise RuntimeError("No package.json found in Phaser project")

    # Run npm install and build if needed
    try:
        # Install dependencies
        subprocess.run(
            ["npm", "ci"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=120,
        )

        # Build for production
        result = subprocess.run(
            ["npm", "run", "build"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=180,
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Phaser web build failed (exit {result.returncode}):\n"
                f"stdout: {result.stdout[-1000:]}\n"
                f"stderr: {result.stderr[-1000:]}"
            )

    except FileNotFoundError:
        raise RuntimeError("npm not found in PATH. Install Node.js for Phaser web build.")
    except subprocess.TimeoutExpired:
        raise RuntimeError("Phaser web build timed out")

    # Copy build output to output_dir
    # Phaser typically outputs to 'dist' or 'build'
    build_dir = project_dir / "dist"
    if not build_dir.exists():
        build_dir = project_dir / "build"

    if not build_dir.exists():
        raise RuntimeError("Phaser build output directory not found (expected 'dist' or 'build')")

    import shutil
    web_files = {}
    for build_file in build_dir.rglob("*"):
        if build_file.is_file():
            rel_path = build_file.relative_to(build_dir)
            dest = output_dir / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(build_file, dest)
            with open(dest, "rb") as f:
                web_files[str(rel_path)] = f.read()

    # Add security headers marker
    web_files["_headers"] = (
        "/index.html\n"
        "  Cross-Origin-Opener-Policy: same-origin\n"
        "  Cross-Origin-Embedder-Policy: require-corp\n"
    )

    return web_files


def build_in_browser_player(
    merged_output: "MergedOutput",
    project_id: str,
    workspace_root: Path,
) -> Dict[str, Dict[str, str]]:
    """
    Build in-browser player exports for all services that support it.

    This is the MAIN entry point called by the conductor pipeline after:
    1. All units reach APPROVED state
    2. L3 verification passes
    3. L4 verification passes (for tier 3+)

    Called automatically - no manual trigger required.

    Returns: {service_id: {file_path: content}} for web exports
    """
    web_exports = {}
    primary_platform = "generic"

    # Determine platform from first service
    for svc_id, tree in merged_output.service_trees.items():
        for file_path, content in tree.items():
            if file_path.endswith((".gd", ".tscn", ".tres")):
                primary_platform = "godot"
                break
            elif file_path.endswith((".js", ".ts", ".html")) and "phaser" in content.lower():
                primary_platform = "phaser"
                break
        if primary_platform != "generic":
            break

    for svc_id, tree in merged_output.service_trees.items():
        svc_output_dir = workspace_root / "projects" / project_id / "web_exports" / svc_id

        try:
            if primary_platform == "godot":
                # Find the project.godot file to determine project root
                project_dir = None
                for file_path in tree.keys():
                    if file_path == "project.godot":
                        project_dir = svc_output_dir
                        break

                if project_dir:
                    # Write project files to temp location for export
                    project_dir.mkdir(parents=True, exist_ok=True)
                    for file_path, content in tree.items():
                        file_full = project_dir / file_path
                        file_full.parent.mkdir(parents=True, exist_ok=True)
                        if isinstance(content, bytes):
                            file_full.write_bytes(content)
                        else:
                            file_full.write_text(content, encoding="utf-8")

                    web_exports[svc_id] = export_godot_web(project_dir, svc_output_dir)

            elif primary_platform == "phaser":
                # Phaser projects are already web-native
                project_dir = svc_output_dir
                project_dir.mkdir(parents=True, exist_ok=True)
                for file_path, content in tree.items():
                    file_full = project_dir / file_path
                    file_full.parent.mkdir(parents=True, exist_ok=True)
                    if isinstance(content, bytes):
                        file_full.write_bytes(content)
                    else:
                        file_full.write_text(content, encoding="utf-8")

                web_exports[svc_id] = export_phaser_web(project_dir, svc_output_dir)

        except Exception as e:
            # Log error but don't fail the whole build
            print(f"[integrator] Web export failed for service {svc_id}: {e}")
            web_exports[svc_id] = {"_error": str(e)}

    return web_exports


def merge_service_systems(systems: List[Unit], contracts: ContractRegistry) -> Dict[str, str]:
    """Merge systems within a single service (simple concatenation for testing)."""
    result = {}
    for system in systems:
        result[f"systems/{system.id}.py"] = f"# {system.title}\n# {system.summary}\n# TODO: implement {system.id}\n"
    return result


def inject_cross_service_client(
    service_tree: Dict[str, str],
    system: Unit,
    dep_contract: UnitContract,
    calling_service_id: str
) -> None:
    """
    Inject cross-service client code into the calling system's generated files.
    Replaces hardcoded URLs with contract-derived endpoints.
    """
    # Find the system's main file in the tree
    system_files = [f for f in service_tree.keys() if system.id in f]
    if not system_files:
        return

    main_file = system_files[0]
    content = service_tree[main_file]

    # Generate client code based on contract
    client_code = generate_cross_service_client(dep_contract, calling_service_id)

    # Inject at end of file or after imports
    injection_point = find_injection_point(content)
    if injection_point >= 0:
        service_tree[main_file] = (
            content[:injection_point] + "\n\n" + client_code + "\n" + content[injection_point:]
        )
    else:
        service_tree[main_file] = content + "\n\n" + client_code


def generate_cross_service_client(contract: UnitContract, calling_service_id: str) -> str:
    """Generate typed client for cross-service call based on contract."""
    lines = [
        f"# Cross-service client for {contract.unit_id} (called from {calling_service_id})",
        f"# Generated from ContractRegistry — DO NOT EDIT MANUALLY",
        "",
        f"class {contract.unit_id.title().replace('_', '')}Client:",
    ]

    for endpoint in contract.endpoints:
        method = endpoint.get("method", "GET")
        path = endpoint.get("path", "/")
        params = endpoint.get("params", [])
        return_type = endpoint.get("return_type", "dict")

        param_str = ", ".join([f"{p['name']}: {p['type']}" for p in params])
        lines.append(f"    async def {endpoint.get('name', 'call')}(self, {param_str}) -> {return_type}:")
        lines.append(f"        \"\"\"{method} {path}\"\"\"")
        param_dict = ", ".join([f'"{p["name"]}": {p["name"]}' for p in params])
        lines.append(f"        return await self._request(\"{method}\", \"{path}\", {{{param_dict}}})")
        lines.append("")

    lines.append("    async def _request(self, method: str, path: str, payload: dict):")
    lines.append(f"        import httpx")
    lines.append(f"        async with httpx.AsyncClient() as client:")
    lines.append(f"            # Service discovery: resolve via env var {contract.unit_id.upper()}_URL")
    lines.append(f"            import os")
    lines.append(f"            base = os.getenv(\"{contract.unit_id.upper()}_URL\", \"http://{contract.unit_id}:8000\")")
    lines.append(f"            resp = await client.request(method, f\"{{base}}{{path}}\", json=payload)")
    lines.append(f"            resp.raise_for_status()")
    lines.append(f"            return resp.json()")

    return "\n".join(lines)


def find_injection_point(content: str) -> int:
    """Find a good place to inject cross-service client code (after imports)."""
    lines = content.split("\n")
    last_import = -1
    for i, line in enumerate(lines):
        if line.strip().startswith(("import ", "from ")):
            last_import = i
    return last_import + 1 if last_import >= 0 else len(content)


def generate_docker_compose(
    services: List[Service],
    contracts: ContractRegistry,
    trees: Dict[str, Dict[str, str]]
) -> str:
    """Generate docker-compose.yml for multi-service deployment."""
    lines = [
        "version: '3.8'",
        "",
        "services:",
    ]

    for svc in services:
        svc_id = svc.id
        contract = contracts.get(svc_id)
        port = 8000  # default

        if contract and contract.endpoints:
            # Try to extract port from first endpoint or use standard
            pass

        lines.append(f"  {svc_id}:")
        lines.append(f"    build: ./{svc_id}")
        lines.append(f"    container_name: {svc_id}")
        lines.append(f"    ports:")
        lines.append(f"      - \"{port}:8000\"")
        lines.append(f"    environment:")

        # Auth env vars from auth_persistence contract
        auth_contract = contracts.get("auth_persistence") or contracts.get("auth_service")
        if auth_contract:
            lines.append(f"      JWT_SECRET: ${{JWT_SECRET}}")
            lines.append(f"      JWT_ALGORITHM: HS256")

        # World server config
        world_contract = contracts.get("world_server")
        if world_contract:
            lines.append(f"      TICK_RATE: ${{TICK_RATE:-20}}")
            lines.append(f"      MAX_PLAYERS: ${{MAX_PLAYERS:-100}}")

        # Database
        lines.append(f"      DATABASE_URL: sqlite:///data/{svc_id}.db")

        # Cross-service URLs (Docker DNS)
        for dep in svc.systems:
            for ext_dep in dep.external_dependencies:
                lines.append(f"      {ext_dep.upper()}_URL: http://{ext_dep}:8000")

        lines.append(f"    volumes:")
        lines.append(f"      - {svc_id}_data:/app/data")
        lines.append(f"    healthcheck:")
        lines.append(f"      test: [\"CMD\", \"curl\", \"-f\", \"http://localhost:8000/health\"]")
        lines.append(f"      interval: 10s")
        lines.append(f"      timeout: 5s")
        lines.append(f"      retries: 5")

        # Only add depends_on if there are external dependencies
        ext_deps = set()
        for dep in svc.systems:
            for ext_dep in dep.external_dependencies:
                ext_deps.add(ext_dep)

        if ext_deps:
            lines.append(f"    depends_on:")
            for ext_dep in sorted(ext_deps):
                lines.append(f"      {ext_dep}:")
                lines.append(f"        condition: service_healthy")
        lines.append("")

    lines.append("volumes:")
    for svc in services:
        lines.append(f"  {svc.id}_data:")

    return "\n".join(lines)


def generate_roblox_multiplace(
    services: List[Service],
    contracts: ContractRegistry,
    trees: Dict[str, Dict[str, str]]
) -> tuple[Dict[str, str], str]:
    """
    Generate Roblox multi-place output:
    - Each service → one .rbxlx place file
    - rojo.json linking all places
    - Cross-service calls → MessagingService + TeleportService
    """
    places = {}

    for svc in services:
        place_name = f"{svc.id}.rbxlx"
        place_content = generate_roblox_place(svc, contracts, trees[svc.id])
        places[place_name] = place_content

    # Generate rojo.json
    rojo = generate_rojo_json(services)

    return places, rojo


def generate_roblox_place(
    service: Service,
    contracts: ContractRegistry,
    tree: Dict[str, str]
) -> str:
    """Generate a single Roblox .rbxlx place file for a service."""
    # This would generate actual .rbxlx XML - simplified here
    lines = [
        "<roblox xmlns:xmime=\"http://www.w3.org/2005/05/xmlmime\" xmlns:xsi=\"http://www.w3.org/2001/XMLSchema-instance\" xsi:noNamespaceSchemaLocation=\"http://www.roblox.com/roblox.xsd\" version=\"4\">",
        "  <Item class=\"DataModel\" referent=\"RBX0\">",
        "    <Properties>",
        f"      <string name=\"Name\">{service.id}</string>",
        "    </Properties>",
        "    <Item class=\"Workspace\" referent=\"RBX1\">",
        "      <Properties>",
        "        <bool name=\"StreamingEnabled\">true</bool>",
        "      </Properties>",
        "    </Item>",
        "    <Item class=\"ReplicatedStorage\" referent=\"RBX2\">",
        "      <Properties/>",
        "    </Item>",
        "    <Item class=\"ServerScriptService\" referent=\"RBX3\">",
        "      <Properties/>",
        "    </Item>",
        "    <Item class=\"StarterPlayerScripts\" referent=\"RBX4\">",
        "      <Properties/>",
        "    </Item>",
    ]

    # Add service scripts from tree
    for filepath, content in tree.items():
        if filepath.endswith(".luau"):
            service_name = service.id
            class_name = "Script" if "server" in filepath.lower() else "LocalScript"
            parent_ref = "RBX3" if class_name == "Script" else "RBX4"
            ref = f"RBX{len(lines)+10}"
            lines.append(f"    <Item class=\"{class_name}\" referent=\"{ref}\">")
            lines.append(f"      <Properties>")
            lines.append(f"        <string name=\"Name\">{filepath.split('/')[-1].replace('.luau', '')}</string>")
            lines.append(f"        <ProtectedString name=\"Source\"><![CDATA[{content}]]></ProtectedString>")
            lines.append(f"      </Properties>")
            lines.append(f"    </Item>")

    lines.extend([
        "  </Item>",
        "</roblox>"
    ])

    return "\n".join(lines)


def generate_rojo_json(services: List[Service]) -> str:
    """Generate rojo.json for multi-place Roblox project."""
    import json

    places = {}
    for svc in services:
        places[svc.id] = {
            "path": f"{svc.id}.rbxlx",
            "services": {
                "ServerScriptService": "ServerScriptService",
                "ReplicatedStorage": "ReplicatedStorage",
                "StarterPlayerScripts": "StarterPlayerScripts",
            }
        }

    rojo = {
        "name": "ProsperGame",
        "tree": {
            "$className": "DataModel",
            "places": places
        }
    }

    return json.dumps(rojo, indent=2)


def fix_cross_service_imports(trees: Dict[str, Dict[str, str]], contracts: ContractRegistry) -> None:
    """
    Fix import paths across all service trees after merge.
    Ensures cross-service imports reference the correct module paths.
    """
    for svc_id, tree in trees.items():
        for filepath, content in tree.items():
            if not filepath.endswith((".py", ".lua", ".luau", ".ts", ".js", ".gd")):
                continue

            # Fix relative imports that cross service boundaries
            new_content = content
            for other_svc_id in trees:
                if other_svc_id == svc_id:
                    continue
                # Replace implicit relative imports with absolute service imports
                new_content = new_content.replace(
                    f"from ..{other_svc_id}",
                    f"from {other_svc_id}"
                ).replace(
                    f"import ..{other_svc_id}",
                    f"import {other_svc_id}"
                )

            tree[filepath] = new_content