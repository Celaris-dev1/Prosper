"""
Game System Merger - Prosper 3.4
===================================
After the Game Conductor builds all individual systems, this module:

1. Collects all generated files from every system task
2. Runs a cross-reference pass to resolve broken imports / missing references
3. Generates a final integration file that wires all entry points together
4. Produces a clean file tree ready for ZIP packaging

The merger is LLM-assisted for the integration pass but rule-based for
file collection and import resolution (cheaper + more reliable).
"""
from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Any, Dict, List, Optional, Tuple

from core.llm import llm_call


# ── Types ──────────────────────────────────────────────────────────────────────

FileTree = Dict[str, str]   # filename → content


# ── Merger ─────────────────────────────────────────────────────────────────────

class GameSystemMerger:
    """
    Merges independently-scaffolded game systems into a single coherent codebase.
    """

    async def merge(
        self,
        system_outputs: List[Dict[str, Any]],  # [{system_id, name, platform_layer, files: {path: content}}]
        title: str,
        platform: str,
        multiplayer: bool,
    ) -> FileTree:
        """
        Main entry point. Returns the merged file tree (path → content).
        """
        # 1. Collect all files, flagging duplicates (later system wins)
        file_tree: FileTree = {}
        for system in system_outputs:
            for path, content in system.get("files", {}).items():
                file_tree[path] = content

        # 2. Fix broken imports across files
        file_tree = _fix_imports(file_tree, platform)

        # 3. Run integration LLM pass - generates entry point + README
        integration = await self._generate_integration(
            file_tree, title, platform, multiplayer, system_outputs
        )
        file_tree.update(integration)

        # 4. Add docker-compose if multiplayer and not already present
        if multiplayer and "docker-compose.yml" not in file_tree:
            file_tree["docker-compose.yml"] = _docker_compose(title)

        # 5. Add .env.example if not present
        if ".env.example" not in file_tree:
            file_tree[".env.example"] = _env_example(multiplayer)

        return file_tree

    async def _generate_integration(
        self,
        file_tree: FileTree,
        title: str,
        platform: str,
        multiplayer: bool,
        system_outputs: List[Dict[str, Any]],
    ) -> FileTree:
        """LLM generates/improves entry point + README."""

        system_summary = "\n".join(
            f"- {s['name']} ({s['system_id']}): {', '.join(s.get('files', {}).keys())}"
            for s in system_outputs
        )

        file_manifest = "\n".join(
            f"  {path} ({len(content)} chars)"
            for path, content in sorted(file_tree.items())
        )

        _deploy_instructions = (
            "WebSocket server setup + deploy instructions (Railway, Render, Fly.io)"
            if multiplayer else
            "Build and distribution instructions"
        )
        _task2 = (
            "Write a server/index.js entry point that imports and starts auth + world server, "
            "binds to PORT env var, graceful shutdown on SIGTERM."
            if multiplayer else
            "Write a brief SETUP.md with platform-specific build steps."
        )
        _extra_file = '"server/index.js": "..."' if multiplayer else '"SETUP.md": "..."'

        prompt = f"""
You are a senior software engineer reviewing a game codebase built from independently scaffolded systems.

Game: {title}
Platform: {platform}
Multiplayer: {multiplayer}

Systems built:
{system_summary}

Files generated:
{file_manifest}

Your tasks:
1. Write a complete README.md with:
   - Project overview
   - Prerequisites and installation steps (npm install, pip install, etc.)
   - How to run (dev mode + production)
   - Environment variables table (from .env.example)
   - {_deploy_instructions}
   - Controls / how to play
2. {_task2}

Return a JSON object: {{ "README.md": "...", {_extra_file} }}
Return ONLY the JSON, no markdown fences.
""".strip()

        try:
            raw = await llm_call(prompt, max_tokens=2000)
            raw = raw.strip()
            if raw.startswith("```"):
                lines = raw.splitlines()
                raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

            import json
            data = json.loads(raw)
            return {k: v for k, v in data.items() if isinstance(v, str)}
        except Exception:
            # Fallback: static README
            return {"README.md": _static_readme(title, platform, multiplayer)}


# ── Import fixer ───────────────────────────────────────────────────────────────

def _fix_imports(file_tree: FileTree, platform: str) -> FileTree:
    """
    Scan JS/TS files for import statements referencing paths that don't exist,
    and attempt to fix them by matching against the actual file tree.
    """
    if platform not in ("phaser+js", "unity+csharp"):
        return file_tree  # Only JS/TS needs this pass for now

    all_paths = set(file_tree.keys())
    fixed: FileTree = {}

    for path, content in file_tree.items():
        if not path.endswith((".js", ".ts", ".mjs")):
            fixed[path] = content
            continue

        def fix_import(match: re.Match) -> str:
            imported = match.group(2)
            if imported.startswith("."):
                # Relative import - check if it resolves
                base = str(PurePosixPath(path).parent)
                candidate = str(PurePosixPath(base) / imported)
                for ext in ("", ".js", ".ts", "/index.js", "/index.ts"):
                    if candidate + ext in all_paths:
                        return match.group(0)  # already fine
                # Try to find closest match by basename
                target_name = PurePosixPath(imported).name
                for p in all_paths:
                    if PurePosixPath(p).stem == target_name:
                        # Rewrite to correct relative path
                        rel = _relative(path, p)
                        return match.group(0).replace(imported, rel)
            return match.group(0)

        # Match: import X from '...' and require('...')
        patched = re.sub(
            r'(import\s+.*?\s+from\s+[\'"])(.*?)([\'"])',
            fix_import, content
        )
        patched = re.sub(
            r'(require\s*\(\s*[\'"])(.*?)([\'"])',
            lambda m: m.group(0),  # leave requires as-is (runtime resolution)
            patched
        )
        fixed[path] = patched

    return fixed


def _relative(from_path: str, to_path: str) -> str:
    """Compute a relative import path from one file to another."""
    from_parts = PurePosixPath(from_path).parent.parts
    to_parts   = PurePosixPath(to_path).parts

    common = 0
    for a, b in zip(from_parts, to_parts[:-1]):
        if a == b:
            common += 1
        else:
            break

    ups = len(from_parts) - common
    rel_parts = [".."] * ups + list(to_parts[common:])
    rel = "/".join(rel_parts)
    if not rel.startswith("."):
        rel = "./" + rel
    # Strip extension for cleaner imports
    if rel.endswith(".js") or rel.endswith(".ts"):
        rel = rel.rsplit(".", 1)[0]
    return rel


# ── Static templates ───────────────────────────────────────────────────────────


def _docker_compose(title: str, scope: str = "medium", server_count: int = 1) -> str:
    """Generate docker-compose.yml based on game scope (CC2-5).
    Epic scope: 4 services (one per server), Large: 3, Medium: 2, Small: 1
    """
    from core.docker_compose_generator import generate_docker_compose
    return generate_docker_compose(title, scope, server_count)
