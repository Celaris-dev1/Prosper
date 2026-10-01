"""
Completeness Validator — Quality Control Layer 1.5
==================================================
Detects placeholder code, missing entry points, and incomplete implementations.

Prevents issues like:
- Functions with only "pass" or "# TODO" in body
- Missing main.py, main.gd, index.html entry points
- Critical game functions not implemented (game_over, take_damage, etc.)

This runs AFTER L1 (syntax check) but BEFORE L3 (playability test).
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List, Set
import re


@dataclass
class CompletenessResult:
    valid: bool
    placeholder_files: List[str]  # Files containing placeholders
    placeholder_patterns: List[str]  # Specific placeholder snippets found
    missing_entry_points: List[str]  # Expected files that don't exist
    missing_critical_functions: List[str]  # Game-critical functions not found
    completeness_score: float  # 0.0 to 1.0
    errors: List[str]


# Placeholder patterns to detect
PLACEHOLDER_PATTERNS = {
    "python": [
        r"^\s*pass\s*$",
        r"^\s*\.\.\.\s*$",
        r"#\s*TODO",
        r"#\s*FIXME",
        r"#\s*placeholder",
        r"raise NotImplementedError",
        r"def \w+\([^)]*\):\s*pass",
    ],
    "javascript": [
        r"//\s*TODO",
        r"//\s*FIXME",
        r"//\s*placeholder",
        r"console\.log\(['\"]TODO",
        r"throw new Error\(['\"]Not implemented",
        r"function \w+\([^)]*\)\s*\{\s*\}",
    ],
    "gdscript": [
        r"^\s*pass\s*$",
        r"#\s*TODO",
        r"#\s*FIXME",
        r"#\s*placeholder",
        r"func \w+\([^)]*\):\s*pass",
        r"#\s*Game Over Logic\s*pass",  # Specific to build 8f1a5d76
    ],
    "lua": [
        r"--\s*TODO",
        r"--\s*FIXME",
        r"--\s*placeholder",
        r"error\(['\"]Not implemented",
        r"function \w+\([^)]*\)\s*end",
    ],
}

# Platform-specific entry points
# v1.txt §1.2 follow-up: a modern Phaser 3 + TypeScript project runs from
# `index.html` which references `src/main.ts` as a module. The old list
# (`main.js`, `game.js`, `index.js`) was written for plain-JS Phaser 2 projects
# and rejects the TS pattern that the conductor actually emits. The check is
# recursive via rglob so any of these under the project dir satisfy it.
# v1.txt second follow-up: even after adding .ts variants, the list still
# demanded `game.js` / `game.ts` / `index.js` (plain JS) which modern Phaser
# 3 projects do not produce — the actual runnable entry is `index.html` and
# the rest are implementation-detail. Collapse the Phaser list to a single
# `index.html` requirement (or, for plain-JS legacy projects, any of the
# old names is fine — handled via the optional-list below).
ENTRY_POINTS = {
    "phaser": ["index.html"],
    "godot": ["main.gd", "project.godot", "Main.tscn"],
    "roblox": ["init.lua", "main.lua"],
    "pygame": ["main.py", "game.py"],
    "unity": ["Main.cs", "GameManager.cs"],
    "generic-web": ["index.html"],
    "generic-backend": ["main.py", "app.py", "server.js"],
}

# Critical game functions that should exist
CRITICAL_FUNCTIONS = {
    "phaser": ["create", "update", "preload"],
    "godot": ["_ready", "_process", "_physics_process"],
    "roblox": ["OnServerEvent", "FireServer", "FireClient"],
    "pygame": ["main", "game_loop", "update", "draw"],
    "unity": ["Start", "Update", "Awake"],
}


def detect_placeholders(file_path: Path, platform: str) -> List[str]:
    """
    Scan a file for placeholder patterns.

    Returns list of placeholder snippets found.
    """
    try:
        content = file_path.read_text()
    except Exception:
        return []

    # Determine language from file extension
    ext = file_path.suffix.lower()
    language = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "javascript",
        ".gd": "gdscript",
        ".lua": "lua",
    }.get(ext)

    if not language or language not in PLACEHOLDER_PATTERNS:
        return []

    patterns = PLACEHOLDER_PATTERNS[language]
    found = []

    for pattern in patterns:
        matches = re.finditer(pattern, content, re.MULTILINE | re.IGNORECASE)
        for match in matches:
            # Get context: the line and 2 lines before for function signature
            start = max(0, match.start() - 200)
            snippet = content[start:match.end()].split('\n')[-3:]
            found.append('\n'.join(snippet).strip())

    return found


# Platforms whose runtime boots ONLY from a flat project root (res:// in Godot).
# For these, the entry point must exist at the project_dir root itself — finding
# `units/integration_pass/project.godot` nested in a subfolder does NOT make a
# runnable game, because the engine resolves entry points relative to the root.
# Every other platform's entry point may legitimately live in a subfolder, so
# keep the recursive search there.
FLAT_ROOT_ENTRY_PLATFORMS = {"godot"}


def find_missing_entry_points(project_dir: Path, platform: str) -> List[str]:
    """
    Check if required entry points exist.

    Returns list of missing entry point files.
    """
    expected = ENTRY_POINTS.get(platform, [])
    if not expected:
        return []

    flat_root = platform.lower() in FLAT_ROOT_ENTRY_PLATFORMS
    missing = []
    for entry_point in expected:
        if flat_root:
            # Godot boots from res:// root: the entry point must be a direct
            # child of the project dir, NOT nested in a unit subfolder. The
            # archive is only runnable when project.godot / main.gd /
            # Main.tscn sit at the top (service.py promotes them there).
            found = (project_dir / entry_point).is_file()
        else:
            # Search recursively (entry point might be in subfolder)
            found = bool(list(project_dir.rglob(entry_point)))
        if not found:
            missing.append(entry_point)

    return missing


def find_missing_critical_functions(project_dir: Path, platform: str) -> List[str]:
    """
    Check if critical game functions are implemented.

    Returns list of missing functions.
    """
    critical = CRITICAL_FUNCTIONS.get(platform, [])
    if not critical:
        return []

    # Collect all function definitions from code files
    defined_functions = set()

    for file_path in project_dir.rglob('*'):
        if not file_path.is_file():
            continue
        if file_path.suffix not in ['.py', '.js', '.ts', '.gd', '.lua', '.cs']:
            continue

        try:
            content = file_path.read_text()

            # Extract function names (language-agnostic heuristic)
            # Python/GDScript: "def name(" or "func name("
            # JavaScript: "function name(" or "name() {" or "name: function"
            # Lua: "function name(" or "function Class:name("
            # C#: "void name(" or "int name("

            patterns = [
                r'\bdef\s+(\w+)\s*\(',
                r'\bfunc\s+(\w+)\s*\(',
                r'\bfunction\s+(\w+)\s*\(',
                r'\b(\w+)\s*\([^)]*\)\s*\{',
                r'\b(?:void|int|bool|float|string)\s+(\w+)\s*\(',
            ]

            for pattern in patterns:
                matches = re.finditer(pattern, content)
                for match in matches:
                    defined_functions.add(match.group(1))

        except Exception:
            continue

    # Check which critical functions are missing
    missing = []
    for func in critical:
        # Case-insensitive match (Unity uses PascalCase, others vary)
        if not any(func.lower() == f.lower() for f in defined_functions):
            missing.append(func)

    return missing


def validate_completeness(
    project_dir: Path,
    platform: str,
    scope: str = "project",
) -> CompletenessResult:
    """
    Run completeness validation on a project or unit directory.

    Args:
        project_dir: Directory containing the code to validate.
        platform: Target platform (e.g., 'phaser', 'godot', 'roblox').
        scope:
            "unit"   — PER-UNIT check: placeholders only. Runs inside the
                       builder after L1. A single game-system unit (e.g.
                       player_controller) legitimately does NOT own the
                       entry point (index.html/main.js come from the
                       integration_pass unit), so entry points and critical
                       functions must NOT be required here — doing so false-
                       flags every non-entry unit.
            "project" — FULL check: placeholders + entry points + critical
                       functions. Runs post-merge on the integrated tree,
                       where the entry point genuinely exists.

    Returns detailed result with all detected issues.
    """
    placeholder_files = []
    all_placeholder_patterns = []

    # The pipeline's own vendored libraries (prosper/three/addons: three.js postprocessing and
    # controls with TODO-style comments) are not the game's code: scanning them scored a finished
    # T7 build 0.4 ("6 files contain placeholder code").
    _VENDORED_TOP = {"prosper", "node_modules"}

    def _vendored(fp: Path) -> bool:
        try:
            return fp.relative_to(project_dir).parts[0] in _VENDORED_TOP
        except Exception:
            return False

    # Scan all code files for placeholders
    for file_path in project_dir.rglob('*'):
        if not file_path.is_file():
            continue
        if file_path.suffix not in ['.py', '.js', '.ts', '.gd', '.lua', '.cs']:
            continue
        if _vendored(file_path):
            continue

        placeholders = detect_placeholders(file_path, platform)
        if placeholders:
            rel_path = str(file_path.relative_to(project_dir))
            placeholder_files.append(rel_path)
            all_placeholder_patterns.extend([
                f"{rel_path}: {p[:80]}" for p in placeholders
            ])

    # Entry points + critical functions only checked at PROJECT scope,
    # where they can genuinely exist (integration pass owns entry points).
    missing_entry_points = []
    missing_critical = []
    if scope == "project":
        missing_entry_points = find_missing_entry_points(project_dir, platform)
        missing_critical = find_missing_critical_functions(project_dir, platform)

    # Calculate completeness score
    # Unit scope scores on placeholders relative to file count (a 1-file unit
    # with one empty stub is 0%, a healthy unit is 100%).
    if scope == "unit":
        code_files = [
            f for f in project_dir.rglob('*')
            if f.is_file() and f.suffix in ('.py', '.js', '.ts', '.gd', '.lua', '.cs') and not _vendored(f)
        ]
        if not code_files:
            completeness_score = 1.0  # No code = nothing to stub (docs/asset unit)
        else:
            completeness_score = 1.0 - (len(placeholder_files) / len(code_files))
    else:
        issues_found = len(placeholder_files) + len(missing_entry_points) + len(missing_critical)
        max_issues = 10  # Arbitrary scale
        completeness_score = max(0.0, 1.0 - (issues_found / max_issues))

    # Determine validity
    errors = []
    valid = True

    if missing_entry_points:
        errors.append(
            f"Missing entry points: {', '.join(missing_entry_points)}. "
            f"Project cannot start without these files."
        )
        valid = False

    if len(placeholder_files) > 3:
        errors.append(
            f"{len(placeholder_files)} files contain placeholder code. "
            f"Game is incomplete."
        )
        valid = False

    if missing_critical:
        errors.append(
            f"Missing critical functions: {', '.join(missing_critical)}. "
            f"Core game loop may not work."
        )
        # Soft warning — critical functions are heuristic, might be implemented differently

    return CompletenessResult(
        valid=valid,
        placeholder_files=placeholder_files,
        placeholder_patterns=all_placeholder_patterns[:10],  # Limit output
        missing_entry_points=missing_entry_points,
        missing_critical_functions=missing_critical,
        completeness_score=completeness_score,
        errors=errors
    )


def format_completeness_report(result: CompletenessResult) -> str:
    """
    Format completeness result as human-readable report.
    """
    lines = []
    lines.append("=" * 60)
    lines.append("COMPLETENESS VALIDATION REPORT")
    lines.append("=" * 60)
    lines.append(f"Overall Score: {result.completeness_score:.1%}")
    lines.append(f"Status: {'✅ PASS' if result.valid else '❌ FAIL'}")
    lines.append("")

    if result.missing_entry_points:
        lines.append("❌ Missing Entry Points:")
        for ep in result.missing_entry_points:
            lines.append(f"  - {ep}")
        lines.append("")

    if result.placeholder_files:
        lines.append(f"⚠️  Files with Placeholder Code ({len(result.placeholder_files)}):")
        for pf in result.placeholder_files[:5]:
            lines.append(f"  - {pf}")
        if len(result.placeholder_files) > 5:
            lines.append(f"  ... and {len(result.placeholder_files) - 5} more")
        lines.append("")

    if result.placeholder_patterns:
        lines.append("Example Placeholders Found:")
        for pp in result.placeholder_patterns[:3]:
            lines.append(f"  {pp}")
        lines.append("")

    if result.missing_critical_functions:
        lines.append("⚠️  Missing Critical Functions:")
        for cf in result.missing_critical_functions:
            lines.append(f"  - {cf}")
        lines.append("")

    if result.errors:
        lines.append("ERRORS:")
        for err in result.errors:
            lines.append(f"  ❌ {err}")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)
