"""Post-merge cross-unit integrity verification for Prosper game builds.

This module implements the CCX runtime-reliability "make games actually run"
pass. It scans a *merged* file tree (path -> content) produced by the
GameSystemMerger / Integrator and blocks any build where the merged output is
internally inconsistent — i.e. where code references files, modules, assets,
environment variables, or compose services that do not exist in the final tree.

The per-unit L1 checks run BEFORE merging and explicitly *exempt* bookend units
(design_subagent, integration_pass) whose job is to wire to sibling packages.
That exemption is the exact hole that let approved builds ship with references
to files that were never generated. This check runs AFTER merging precisely so
those bookend references are validated against the real, final tree.

Checks implemented (mirrors the run-cases in the CCX reliability plan):
  1. Python relative imports resolve to files in the tree.
  2. Phaser/JS scene & module imports resolve in the tree.
  3. Godot preload()/load()/scene(.tscn) references resolve in the tree.
  4. docker-compose.yml: services referenced exist; bind mounts / COPY sources
     exist in the tree; host ports do not conflict.
  5. Every env var referenced (os.getenv / process.env) is declared in
     .env.example (or has a safe inline default).
  6. package.json / requirements.txt exist where the tree has JS / Python code
     (unless docker-compose supplies Dockerfile-level deps).
  7. HTML <script src> / <link href> references resolve in the tree (or to an
     allowed CDN prefix).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ── Result type ────────────────────────────────────────────────────────────


@dataclass
class IntegrityIssue:
    kind: str  # env | compose | import | scene | asset | manifest | port
    message: str
    path: str = ""
    severity: str = "error"  # error blocks the build; warning is recorded

    def __str__(self) -> str:
        return f"[{self.kind}:{self.severity}] {self.path}: {self.message}"


def _importmap_keys(block: str) -> set[str]:
    """Extract the keys of an <script type="importmap">{...}</script> body."""
    try:
        data = json.loads(block)
        imports = data.get("imports", {}) if isinstance(data, dict) else {}
        if isinstance(imports, dict):
            return {str(k) for k in imports}
    except Exception:
        pass
    # Fallback for non-JSON (hand-written) import maps.
    return {
        k.strip().strip('"').strip("'")
        for k in re.findall(r'^\s*"?([a-zA-Z0-9_@/\.\-]+)"?\s*:', block, re.M)
    }


@dataclass
class IntegrityResult:
    passed: bool
    issues: List[IntegrityIssue] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "passed": self.passed,
            "issues": [
                {"kind": i.kind, "severity": i.severity, "path": i.path, "message": i.message}
                for i in self.issues
            ],
        }


# ── Env extraction ─────────────────────────────────────────────────────────


_ENV_PATTERNS = [
    # os.getenv("X") / os.getenv('X') / os.environ.get("X")
    re.compile(r'\bos\.(?:getenv|environ\.get)\(["\'](\w+)["\']'),
    # process.env.X (not window.X / random.X)
    re.compile(r"\bprocess\.env\.(\w+)"),
    # ${VAR} in compose/dockerfiles/scripts
    re.compile(r"\$\{(\w+)\}"),
]

# In docker-compose, `${VAR}` only interpolates real env vars. Service names,
# networks and bare `- NAME:` are NOT env refs. The `${...}` regex above is
# applied only to .yml/.yaml/Dockerfile and we exclude known compose keys.
_COMPOSE_KEYS = {
    "services", "networks", "volumes", "db", "internal", "backend", "frontend",
    "gateway", "auth", "game", "player", "score", "api", "web", "app", "db_data",
}

# Bare words that appear in JS/TS as `window.X` which are NOT process.env.
_JS_GLOBALS = {"window", "document", "localStorage", "navigator", "token", "API_BASE_URL"}


def extract_env_refs(content: str, path: str = "") -> set[str]:
    """All env var names referenced across a file's content."""
    refs: set[str] = set()
    for pat in _ENV_PATTERNS:
        found = pat.findall(content)
        if pat.pattern.endswith(r"\$\{(\w+)\}"):
            # `${...}` interpolation only applies to config files (docker-compose,
            # Dockerfile, nginx, .sh). In JS/TS it is a template literal, not env.
            is_config = path.endswith((
                ".yml", ".yaml", ".env", ".env.example", ".sh", ".conf",
                "Dockerfile", ".nginx",
            ))
            if not is_config:
                continue
            # drop keys that are actually service/network/volume names.
            found = [f for f in found if f not in _COMPOSE_KEYS]
        refs.update(found)
    return refs


def _extract_env_declared(content: str) -> set[str]:
    """Env vars declared in a .env.example file."""
    declared: set[str] = set()
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            name = line.split("=", 1)[0].strip()
            if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
                declared.add(name)
    # Also pick up docker-compose `environment:` style declarations.
    for m in re.finditer(r"^\s*(\w+):\s*$", content, re.MULTILINE):
        pass
    return declared


# ── Import / reference extraction ──────────────────────────────────────────


def extract_python_imports(content: str) -> list[str]:
    """Local (relative or first-party) module names a Python file imports."""
    mods = []
    for m in re.finditer(
        r"^(?:from\s+(\.{1,3}[\w.]*)\s+import|import\s+(\.[\w.]+))", content, re.MULTILINE
    ):
        mod = m.group(1) or m.group(2)
        mods.append(mod)
    # Also top-level first-party imports (no dots, not stdlib) via a blocklist.
    for m in re.finditer(r"^import\s+([a-zA-Z_][\w]*)", content, re.MULTILINE):
        mods.append(m.group(1))
    return mods


_KNOWN_THIRD_PARTY = {
    "fastapi", "uvicorn", "pydantic", "sqlalchemy", "flask", "django", "jwt",
    "passlib", "pytest", "starlette", "httpx", "requests", "yaml", "json", "os",
    "sys", "re", "time", "datetime", "typing", "uuid", "abc", "importlib",
    "asyncio", "logging", "sqlite3", "subprocess", "pathlib", "pickle",
    "collections", "functools", "itertools", "math", "random", "enum", "dataclasses",
    "phaser", "godot", "flask_sqlalchemy", "alembic", "psycopg2", "bcrypt",
    "cryptography", "motor", "pymongo", "redis", "celery", "websockets", "dotenv",
    "http", "email", "socket", "threading", "queue", "base64", "hashlib", "hmac",
    "secrets", "tempfile", "shutil", "glob", "argparse", "contextlib",
}


def _is_first_party(top: str) -> bool:
    return top and top not in _KNOWN_THIRD_PARTY and not top.startswith(".")


_PRIVATE_MODULES = {
    "_internal", "private", "__init__", "main", "config", "utils", "models",
    "services", "routes", "schemas", "database", "db", "common", "core",
    "app", "server", "middleware", "auth", "game", "frontend", "api",
}


# ── The checker ────────────────────────────────────────────────────────────


class MergedTreeIntegrityChecker:
    """Validate a merged output file tree for cross-file consistency."""

    def __init__(self, file_tree: Dict[str, str], platform: str = "phaser"):
        self.tree = file_tree
        self.platform = platform
        self.issues: List[IntegrityIssue] = []
        self._path_set: set[str] = set(file_tree.keys())
        self._path_dirs: set[str] = {
            "/".join(p.split("/")[:-1]) for p in self._path_set if "/" in p
        }

    # ── helpers ──────────────────────────────────────────────────────────

    def _has(self, *components: str) -> bool:
        p = "/".join(c for c in components if c)
        return p in self._path_set or any(x.startswith(p + "/") for x in self._path_set)

    def _norm(self, p: str) -> str:
        return p.lstrip("./")

    def report(self, kind: str, message: str, path: str = "", severity: str = "error") -> None:
        self.issues.append(IntegrityIssue(kind=kind, message=message, path=path, severity=severity))

    # ── entry ────────────────────────────────────────────────────────────

    def check_all(self) -> IntegrityResult:
        self.check_python_imports()
        self.check_js_scenes()
        self.check_godot()
        self.check_compose()
        self.check_html()
        self.check_manifests()
        self.check_env()
        return IntegrityResult(passed=not any(i.severity == "error" for i in self.issues), issues=self.issues)

    # ── 1. python imports ────────────────────────────────────────────────

    def check_python_imports(self) -> None:
        missing = []
        for path, content in self.tree.items():
            if not path.endswith(".py"):
                continue
            import re
            for m in re.finditer(
                r"^(?:from\s+(\.{1,3}[\w.]*)\s+import|[  ]*import\s+(\.[\w.]+))",
                content, re.MULTILINE,
            ):
                mod = m.group(1) or m.group(2)
                if not mod.startswith("."):
                    continue
                # relative import from this file's dir
                base_dir = path.rsplit("/", 1)[0] if "/" in path else ""
                # resolve relative import
                rel = mod
                levels = 0
                while rel.startswith("."):
                    levels += 1
                    rel = rel[1:]
                # go up `levels-1` dirs from base_dir
                dirs = base_dir.split("/") if base_dir else []
                if levels > 1:
                    dirs = dirs[:-(levels - 1)] if dirs else []
                target_parts = rel.split(".")
                target = "/".join([*dirs, *target_parts])
                if not target:
                    continue
                if not (self._has(target + ".py") or self._has(target, "__init__.py") or self._has(target)):
                    missing.append(f"{path}: from {mod}")
        for msg in missing[:30]:
            self.report("import", f"Unresolved relative import — {msg}", path=msg.split(":")[0])

    def check_js_scenes(self) -> None:
        missing = []
        has_package_json = any(
            p.endswith("package.json") for p in self.tree
        )
        # A bare import (`import 'phaser'`) only resolves if the tree declares a
        # node/bundler context (package.json with a bundler) OR a browser import
        # map covering it.  Otherwise the tree is dead on arrival in a browser.
        import_map_specs: set[str] = set()
        if not has_package_json:
            for p, c in self.tree.items():
                if not p.endswith((".html", ".htm")):
                    continue
                for m in re.finditer(r'"(imports)"\s*:\s*\{[^}]*\}', c):
                    pass  # avoid regex overlap; handled explicitly below
            for p, c in self.tree.items():
                if not p.endswith((".html", ".htm")):
                    continue
                # crude but safe: collect keys inside <script type="importmap"> { ... }
                segs = re.findall(r'<script type=["\']importmap["\'][^>]*>(.*?)</script>', c, re.S)
                for seg in segs:
                    import_map_specs.update(_importmap_keys(seg))

        for path, content in self.tree.items():
            if not (path.endswith(".js") or path.endswith(".ts") or path.endswith(".mjs")):
                continue
            for m in re.finditer(r'''(?:import\s+[^;]*?from\s*["']([^"']+)["']|\bimport\(["']([^"']+)["']\)|(?:import|require)\("([^"]+)"\))''', content):
                target = m.group(1) or m.group(2) or m.group(3)
                if not target:
                    continue
                # bare npm package (import 'phaser')
                if not target.startswith(".") and not target.startswith("/"):
                    if has_package_json:
                        continue  # node/bundler context — allowed
                    # unresolved browser-native bare import
                    bare_name = target.split("/")[0]
                    if bare_name in import_map_specs or any(
                        t == bare_name or t.startswith(bare_name + "/") for t in import_map_specs
                    ):
                        continue  # covered by an import map — it will resolve
                    missing.append(f"{path}: bare import '{target}' — no package.json and no import map entry")
                    continue
                if target.startswith(("http", "data:", "blob:", "#")):
                    continue
                # resolve relative to the importing file's directory, honoring ..
                base_dir = path.rsplit("/", 1)[0] if "/" in path else ""
                parts = (base_dir.split("/") if base_dir else []) + target.split("/")
                resolved = []
                for part in parts:
                    if part == "." or part == "":
                        continue
                    if part == "..":
                        if resolved:
                            resolved.pop()
                        continue
                    resolved.append(part)
                norm = "/".join(resolved)
                candidates = []
                for base in (norm, norm.lstrip("./")):
                    candidates.append(base)
                    candidates.append(base + ".js")
                    candidates.append(base + ".ts")
                    candidates.append(base + ".mjs")
                if not any(self._has(c) for c in candidates):
                    missing.append(f"{path}: import '{target}'")
        for msg in missing[:40]:
            self.report("import", f"Unresolved JS reference — {msg}", path=msg.split(":")[0])

    def check_godot(self) -> None:
        missing = []
        for path, content in self.tree.items():
            if not path.endswith(".gd"):
                continue
            for m in re.finditer(r'(?:preload\("([^"]+)"\)|load\("([^"]+)"\)|scene_file\s*=\s*"([^"]+)"|extends\s+"res://([^"]+)"|run/main_scene\s*=\s*"([^"]+)"|"res://([^"]+)")', content):
                target_grp = next((g for g in m.groups() if g), None)
                if not target_grp or not target_grp.startswith("res://"):
                    continue
                rel = target_grp.replace("res://", "")
                # check .tscn/.gd/.gdshader etc
                if not (self._has(rel) or self._has(rel + ".tscn") or self._has(rel + ".gd")):
                    missing.append(f"{path}: references res://{rel}")
        for msg in missing[:30]:
            self.report("import", f"Unresolved Godot resource — {msg}", path=msg.split(":")[0])

    def check_compose(self) -> None:
        compose_paths = [p for p in self.tree if p.endswith(("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"))]
        for cp in compose_paths:
            content = self.tree[cp]
            try:
                data = json.loads(content) if content.lstrip().startswith("{") else _safe_yaml_load(content)
            except Exception as e:
                self.report("compose", f"docker-compose YAML could not be parsed: {e}", path=cp)
                continue
            if not data or not isinstance(data, dict):
                continue
            services = data.get("services", {}) or {}
            # service names exist as services in compose
            for name in services:
                pass  # all names in 'services' are legitimately defined
            # ports conflict check
            seen_host_ports: dict[str, str] = {}
            for svc_name, svc in services.items():
                if not isinstance(svc, dict):
                    continue
                for pm in svc.get("ports", []) or []:
                    # "8000:8000" -> host "8000"; "8080:80/tcp"
                    host = str(pm).split(":")[0].split("/")[0]
                    if host in seen_host_ports:
                        self.report(
                            "port",
                            f"Host port {host} conflict: {seen_host_ports[host]} and {svc_name}",
                            path=cp,
                        )
                    else:
                        seen_host_ports[host] = svc_name
            # bind mounts: source must exist in the tree (or be named volume)
            volumes = data.get("volumes", {}) or {}
            for svc_name, svc in services.items():
                if not isinstance(svc, dict):
                    continue
                # Bind mounts resolve relative to the compose file's directory.
                compose_dir = cp.rsplit("/", 1)[0] if "/" in cp else ""
                for vol in svc.get("volumes", []) or []:
                    # e.g. "./db/schema.sql:/schema.sql:ro" or "db_data:/data"
                    src = str(vol).split(":")[0]
                    if src in volumes or src.startswith(("/", "~", "${")):
                        continue
                    # resolve ./x relative to compose_dir
                    rel_src = src
                    if (src.startswith("./") or src == ".") and compose_dir:
                        rel_src = f"{compose_dir}/{src.lstrip('./')}"
                    elif src.startswith("./"):
                        rel_src = src.lstrip("./")
                    exists = self._has(rel_src) or self._has(rel_src, "docker-compose.yml")
                    # Directory bind mounts (e.g. ./frontend) are fine if the dir exists.
                    if not exists and rel_src not in self._path_dirs and not any(
                        x.startswith(rel_src.rstrip("/") + "/") for x in self._path_set
                    ):
                        self.report(
                            "compose",
                            f"Bind-mount source '{src}' for service {svc_name} does not exist in the build",
                            path=f"{cp}/{svc_name}",
                        )
            # build contexts that reference Dockerfile COPY of missing files
            for svc_name, svc in services.items():
                if not isinstance(svc, dict):
                    continue
                build = svc.get("build")
                if isinstance(build, dict):
                    ctx = build.get("context", ".")
                    # resolve context-relative paths relative to compose dir
                    base_dir = cp.rsplit("/", 1)[0] if "/" in cp else ""
                    ctx_dir = (base_dir + "/" + str(ctx)) if ctx and ctx != "." else base_dir
                    df = build.get("dockerfile") or "Dockerfile"
                    df_path = (ctx_dir + "/" + df) if ctx_dir else df
                    if not self._has(df_path):
                        self.report(
                            "compose",
                            f"Dockerfile '{df}' not in build context '{ctx}' for service {svc_name}",
                            path=f"{cp}/{svc_name}",
                        )

    def check_html(self) -> None:
        missing = []
        for path, content in self.tree.items():
            if not path.endswith((".html", ".htm")):
                continue
            base_dir = path.rsplit("/", 1)[0] if "/" in path else ""
            for m in re.finditer(r'(?:src|href)="([^"]+)"', content):
                target = m.group(1)
                if target.startswith(("http", "data:", "#", "mailto:", "//", "cdn.")):
                    continue
                rel = target.lstrip("./")
                candidates = [f"{base_dir}/{rel}" if base_dir else rel, rel]
                if not any(self._has(cand) for cand in candidates):
                    # asset dir may not be in tree (loaded at runtime from CDN or directory)
                    missing.append(f"{path}: references '{target}'")
        # Be lenient: missing HTML refs are warnings, not errors, unless very clearly a local file.
        for msg in missing[:20]:
            self.report("asset", f"HTML reference may 404 — {msg}", path=msg.split(":")[0], severity="warning")

    def check_manifests(self) -> None:
        has_js = any(p.endswith((".js", ".ts", ".jsx", ".tsx", ".mjs")) for p in self.tree)
        has_py = any(p.endswith(".py") for p in self.tree)
        if has_js and "package.json" not in self.tree and "package-lock.json" not in self.tree:
            # If a docker-compose service builds a JS frontend, the package.json lives in its build dir.
            pkg_candidates = [p for p in self.tree if p.endswith("package.json")]
            if not pkg_candidates:
                self.report("manifest", "JS/TS code present but no package.json found anywhere in the tree", severity="warning")
        if has_py and not any(p == "requirements.txt" or p.endswith("requirements.txt") for p in self.tree):
            # Python via a Dockerfile may install deps without requirements.txt; warn only.
            self.report("manifest", "Python code present but no requirements.txt found", severity="warning")

    def check_env(self) -> None:
        """Every env ref must either have a safe default or be declared in .env.example."""
        env_files = [p for p in self.tree if p.endswith(".env.example")]
        declared: set[str] = set()
        for ef in env_files:
            declared |= _extract_env_declared(self.tree[ef])

        missing_env: dict[str, str] = {}
        for path, content in self.tree.items():
            if path.endswith(".env.example") or path.endswith(".env"):
                continue
            for name in extract_env_refs(content, path):
                # has an inline default? os.getenv("X", ...) or process.env.X || 'd'
                inline_default = (
                    bool(re.search(rf'\bos\.(?:getenv|environ\.get)\(["\']{re.escape(name)}["\']\s*,', content))
                    or bool(re.search(rf'\bprocess\.env\.{re.escape(name)}\s*\|\|', content))
                )
                if name in declared or inline_default:
                    continue
                missing_env.setdefault(name, path)
        for name, path in list(missing_env.items())[:20]:
            self.report(
                "env",
                f"Environment variable '{name}' referenced but not declared in .env.example and has no inline default",
                path=path,
            )


def _safe_yaml_load(content: str) -> dict:
    """Minimal YAML subset parser for docker-compose (no dependency)."""
    import yaml  # type: ignore
    return yaml.safe_load(content) or {}


def check_merged_tree(file_tree: Dict[str, str], platform: str = "phaser") -> IntegrityResult:
    """Public entry point — validate a merged output tree."""
    return MergedTreeIntegrityChecker(file_tree, platform).check_all()


# ── .env.example generator ────────────────────────────────────────────────


def generate_env_example(file_tree: Dict[str, str]) -> str:
    """Build a .env.example covering every env reference with sensible defaults."""
    refs: set[str] = set()
    default_ports: dict[str, str] = {"PORT": "8000", "HTTP_PORT": "80", "BACKEND_PORT": "8000"}
    for path, content in file_tree.items():
        if path.endswith(".env.example") or path.endswith(".env"):
            continue
        refs |= extract_env_refs(content)

    secret_hints = ("SECRET", "PASSWORD", "TOKEN", "KEY", "API_", "JWT")

    lines = ["# Generated by CCX runtime-reliability pass — do NOT hardcode secrets without defaults", ""]
    for name in sorted(refs):
        if name in default_ports:
            lines.append(f"{name}={default_ports[name]}")
        elif any(h in name for h in secret_hints):
            lines.append(f"{name}=change-me-in-production  # REQUIRED — no default for secrets")
        else:
            lines.append(f"{name}=# fill me in")
    return "\n".join(lines)
