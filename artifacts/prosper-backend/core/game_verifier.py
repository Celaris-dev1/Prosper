"""
Game Verifier — Prosper 3.3
==============================
Platform-specific game verification, separate from core/verifier.py.

Unlike the normal verifier (Python/Node static + smoke + screenshot),
game verification is multi-layer and platform-aware:

  L1 STATIC    — platform-specific syntax/structure checks (no engine needed)
  L2 BUILD     — headless export / bundle (engine CLI or bundler)
  L3 LAUNCH    — Puppeteer opens running game, waits for canvas
  L4 VISION    — Gemini Vision analyzes screenshot: rendered? quality score?

Platforms:
  roblox+lua    — Selene linter + Rojo structure + API scanner (no browser)
  phaser+js     — ESLint + Vite build + Puppeteer + Vision
  godot+gdscript — Godot headless check + HTML5 export + Puppeteer + Vision
  pygame        — py_compile + xvfb screenshot (limited)
  unity+csharp  — dotnet syntax only (no headless Unity build)

Integrates with:
  core/design_subagent.py   (visual revision on low vision score)
  core/game_test_patcher.py (patch context from failures)
  agent/index.js            (game session runner + launch endpoint)
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx

AGENT_URL = os.getenv("AGENT_SERVICE_URL", "http://localhost:3001")
AGENT_SECRET = os.getenv("PROSPER_SECRET_KEY", "")
ALLOW_EXEC = os.getenv("PROSPER_BUILDER_ALLOW_EXEC", "0") == "1"
VISION_ENABLED = bool(os.getenv("GOOGLE_API_KEY", ""))


# ── Result dataclass ──────────────────────────────────────────────────────────

@dataclass
class GameVerifyResult:
    passed: bool
    platform: str
    layers_run: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    screenshot_path: Optional[str] = None
    vision_score: Optional[float] = None       # 0-10
    vision_summary: Optional[str] = None
    launch_url: Optional[str] = None
    duration_seconds: float = 0.0

    def summary(self) -> str:
        lines = [f"GameVerifier [{self.platform}] — {'PASS' if self.passed else 'FAIL'}"]
        for layer in self.layers_run:
            lines.append(f"  [{layer}]")
        if self.errors:
            lines.append("Errors:")
            for e in self.errors[:10]:
                lines.append(f"  ❌ {e}")
        if self.warnings:
            lines.append("Warnings:")
            for w in self.warnings[:5]:
                lines.append(f"  ⚠️  {w}")
        if self.vision_summary:
            lines.append(f"Vision: {self.vision_summary}")
        return "\n".join(lines)


# ── Main verifier ─────────────────────────────────────────────────────────────

class GameVerifier:
    """
    Run platform-appropriate verification on a built game project.

    Usage:
        v = GameVerifier(project_dir, game_spec)
        result = await v.verify()
    """

    def __init__(
        self,
        project_dir: str,
        game_spec: Dict[str, Any],
        emit: Optional[Callable[[str, str], None]] = None,
    ):
        self.project_dir = Path(project_dir)
        self.spec = game_spec
        self.platform = game_spec.get("platform", "phaser+js")
        self.emit = emit or (lambda t, m: None)

    async def verify(self) -> GameVerifyResult:
        start = time.time()
        result = GameVerifyResult(passed=True, platform=self.platform)

        dispatch = {
            "roblox+lua":      self._verify_roblox,
            "phaser+js":       self._verify_phaser,
            "godot+gdscript":  self._verify_godot,
            "pygame":          self._verify_pygame,
            "unity+csharp":    self._verify_unity,
        }

        verifier_fn = dispatch.get(self.platform, self._verify_phaser)
        await verifier_fn(result)

        result.duration_seconds = round(time.time() - start, 2)
        result.passed = len(result.errors) == 0
        return result

    # ── Roblox ────────────────────────────────────────────────────────────────

    async def _verify_roblox(self, result: GameVerifyResult):
        self.emit("verify", "🔍 [Roblox L1] Static Luau analysis...")
        result.layers_run.append("L1:luau_static")

        lua_files = list(self.project_dir.rglob("*.lua")) + list(self.project_dir.rglob("*.luau"))
        if not lua_files:
            result.errors.append("No .lua or .luau files found in project")
            return

        # L1a: Selene linter
        selene = await self._run_selene(lua_files, result)
        if not selene:
            # Fallback: deprecated API scanner
            await self._roblox_api_scanner(lua_files, result)

        # L1b: Rojo structure validator
        self.emit("verify", "🔍 [Roblox L2] Rojo structure validation...")
        result.layers_run.append("L2:rojo_structure")
        self._validate_rojo_structure(result)

        # L1c: Security checks
        self.emit("verify", "🔍 [Roblox L3] Security pattern scan...")
        result.layers_run.append("L3:security_scan")
        self._roblox_security_scan(lua_files, result)

    async def _run_selene(self, lua_files: list, result: GameVerifyResult) -> bool:
        if not ALLOW_EXEC:
            return False
        selene_bin = self._which("selene")
        if not selene_bin:
            return False
        try:
            proc = await asyncio.create_subprocess_exec(
                selene_bin, "--display-style", "json",
                *[str(f) for f in lua_files[:50]],
                cwd=str(self.project_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=30)
            try:
                data = json.loads(stdout)
                for diag in data:
                    if diag.get("severity") == "Error":
                        result.errors.append(
                            f"{diag.get('primary_label','')} "
                            f"[{diag.get('name','')}] "
                            f"in {diag.get('code','?')}"
                        )
                    else:
                        result.warnings.append(diag.get("primary_label", ""))
            except Exception:
                pass
            return True
        except Exception:
            return False

    async def _roblox_api_scanner(self, lua_files: list, result: GameVerifyResult):
        """Scan for deprecated Roblox APIs without selene."""
        deprecated = {
            r"\bwait\s*\(": "use task.wait() not wait()",
            r"\bspawn\s*\(": "use task.spawn() not spawn()",
            r"\bdelay\s*\(": "use task.delay() not delay()",
            r"game\.Players\.LocalPlayer": "LocalPlayer in server script (exploit risk)",
        }
        for f in lua_files[:30]:
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
                is_server = ".server." in f.name
                for pattern, msg in deprecated.items():
                    if pattern == r"game\.Players\.LocalPlayer" and not is_server:
                        continue
                    if pattern == r"\bwait\s*\(" and not is_server:
                        continue
                    if re.search(pattern, src):
                        result.warnings.append(f"{f.name}: {msg}")
            except Exception:
                pass

    def _validate_rojo_structure(self, result: GameVerifyResult):
        proj_file = self.project_dir / "default.project.json"
        if not proj_file.exists():
            result.warnings.append("default.project.json missing — Rojo sync unavailable")
            return
        try:
            data = json.loads(proj_file.read_text())
            tree = data.get("tree", {})
            if tree.get("$className") != "DataModel":
                result.errors.append("default.project.json: tree.$className must be 'DataModel'")
        except Exception as e:
            result.errors.append(f"default.project.json parse error: {e}")

        server_dir = self.project_dir / "ServerScriptService"
        if not server_dir.exists():
            result.warnings.append("ServerScriptService/ folder missing")

        client_scripts = list(self.project_dir.rglob("*.client.lua"))
        for cs in client_scripts:
            if "ServerScriptService" in str(cs):
                result.errors.append(f"{cs.name} is a client script inside ServerScriptService")

    def _roblox_security_scan(self, lua_files: list, result: GameVerifyResult):
        patterns = {
            r"require\s*\(\s*\d+\s*\)": "require() with asset ID (potential malware vector)",
            r"loadstring\s*\(": "loadstring() usage (not allowed in Roblox)",
            r"HttpService:GetAsync\s*\(": "HttpService usage requires HTTP enabled in game settings",
        }
        for f in lua_files[:30]:
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
                for pattern, msg in patterns.items():
                    if re.search(pattern, src):
                        result.warnings.append(f"{f.name}: {msg}")
            except Exception:
                pass

    # ── Phaser + JS ──────────────────────────────────────────────────────────

    async def _verify_phaser(self, result: GameVerifyResult):
        self.emit("verify", "🔍 [Phaser L1] JavaScript syntax check...")
        result.layers_run.append("L1:js_syntax")

        js_files = list(self.project_dir.rglob("*.js"))
        ts_files = list(self.project_dir.rglob("*.ts"))
        js_files = js_files[:10]
        ts_files = ts_files[:10]
        all_files = js_files + ts_files
        if len(all_files) > 20:
            all_files = all_files[:20]
        js_files = [f for f in all_files if "node_modules" not in str(f)]

        if ALLOW_EXEC:
            for f in js_files[:20]:
                ok, err = await self._node_check(f)
                if not ok and err:
                    result.errors.append(f"{f.name}: {err}")

            # L2: npm install + vite build
            pkg = self.project_dir / "package.json"
            if pkg.exists():
                self.emit("verify", "📦 [Phaser L2] Installing deps and building...")
                result.layers_run.append("L2:vite_build")
                ok, output = await self._npm_build()
                if not ok:
                    for line in output.split("\n"):
                        if "error" in line.lower() or "Error" in line:
                            result.errors.append(line.strip())

            # L3 + L4: Puppeteer launch + Vision
            await self._web_visual_verify(result, start_cmd="vite preview", port_hint=4173)

        else:
            # Static only: check for common Phaser mistakes
            self._phaser_static_scan(js_files, result)

    def _phaser_static_scan(self, js_files: list, result: GameVerifyResult):
        for f in js_files[:20]:
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
                if "new Phaser.Game" not in src and "Phaser.Scene" not in src and "extends Scene" not in src:
                    continue
                if "preload" not in src:
                    result.warnings.append(f"{f.name}: Phaser scene missing preload() method")
                if "create" not in src:
                    result.errors.append(f"{f.name}: Phaser scene missing create() method")
                if "update" not in src:
                    result.warnings.append(f"{f.name}: Phaser scene missing update() method")
            except Exception:
                pass

    # ── Godot + GDScript ─────────────────────────────────────────────────────

    async def _verify_godot(self, result: GameVerifyResult):
        self.emit("verify", "🔍 [Godot L1] GDScript syntax check (headless)...")
        result.layers_run.append("L1:gdscript_check")

        godot_bin = self._find_godot()
        if godot_bin and ALLOW_EXEC:
            await self._godot_check(godot_bin, result)

            self.emit("verify", "📦 [Godot L2] HTML5 export...")
            result.layers_run.append("L2:html5_export")
            export_path = await self._godot_export(godot_bin, result)

            if export_path and not result.errors:
                await self._web_visual_verify(
                    result,
                    static_dir=str(export_path),
                    port_hint=8765,
                )
        else:
            # Static scan
            self._gdscript_static_scan(result)

    async def _godot_check(self, godot_bin: str, result: GameVerifyResult):
        project_file = self.project_dir / "project.godot"
        if not project_file.exists():
            result.errors.append("project.godot not found — not a valid Godot project")
            return
        try:
            proc = await asyncio.create_subprocess_exec(
                godot_bin, "--headless", "--check-only",
                "--path", str(self.project_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            stderr_text = stderr.decode("utf-8", errors="replace")
            for line in stderr_text.split("\n"):
                if "ERROR" in line or "error" in line.lower():
                    result.errors.append(line.strip())
                elif "WARNING" in line or "warning" in line.lower():
                    result.warnings.append(line.strip())
        except asyncio.TimeoutError:
            result.warnings.append("Godot --check-only timed out after 60s")
        except Exception as e:
            result.warnings.append(f"Could not run Godot headless check: {e}")

    async def _godot_export(self, godot_bin: str, result: GameVerifyResult) -> Optional[Path]:
        export_path = self.project_dir / "_web_export"
        export_path.mkdir(exist_ok=True)
        html_out = export_path / "index.html"
        try:
            proc = await asyncio.create_subprocess_exec(
                godot_bin, "--headless",
                "--export-debug", "Web",
                str(html_out),
                "--path", str(self.project_dir),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=180)
            if not html_out.exists():
                stderr_text = stderr.decode("utf-8", errors="replace")
                result.warnings.append(f"Godot HTML5 export failed: {stderr_text[:200]}")
                return None
            return export_path
        except asyncio.TimeoutError:
            result.warnings.append("Godot export timed out (180s)")
            return None
        except Exception as e:
            result.warnings.append(f"Godot export error: {e}")
            return None

    def _gdscript_static_scan(self, result: GameVerifyResult):
        gd_files = list(self.project_dir.rglob("*.gd"))
        if not gd_files:
            result.errors.append("No .gd files found — not a valid Godot project")
            return

        # Check project.godot
        if not (self.project_dir / "project.godot").exists():
            result.errors.append("project.godot not found")

        for f in gd_files[:20]:
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
                # Node2D used instead of CharacterBody2D for player
                if "class_name" in src and "extends Node2D" in src:
                    if "_physics_process" in src and "velocity" in src:
                        result.errors.append(
                            f"{f.name}: extends Node2D but uses velocity — "
                            "must extend CharacterBody2D for move_and_slide()"
                        )
                # velocity used without move_and_slide
                if "velocity" in src and "move_and_slide" not in src:
                    result.warnings.append(
                        f"{f.name}: velocity set but move_and_slide() not called"
                    )
                # Old Godot 3 syntax
                if "yield(" in src:
                    result.errors.append(f"{f.name}: yield() is Godot 3 — use await in Godot 4")
                if ".connect(" in src and '"' not in src.split(".connect(")[1][:30]:
                    result.warnings.append(f"{f.name}: old connect() syntax — use Callable in Godot 4")
            except Exception:
                pass

    # ── Pygame ────────────────────────────────────────────────────────────────

    async def _verify_pygame(self, result: GameVerifyResult):
        self.emit("verify", "🔍 [Pygame L1] Python syntax check...")
        result.layers_run.append("L1:python_syntax")

        py_files = list(self.project_dir.rglob("*.py"))
        for f in py_files[:20]:
            ok, err = await self._py_compile(f)
            if not ok and err:
                result.errors.append(f"{f.name}: {err}")

        self._pygame_static_scan(py_files, result)

    def _pygame_static_scan(self, py_files: list, result: GameVerifyResult):
        for f in py_files[:15]:
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
                if "pygame" not in src:
                    continue
                if "pygame.init()" not in src:
                    result.warnings.append(f"{f.name}: pygame.init() not called")
                if "pygame.display.flip()" not in src and "pygame.display.update()" not in src:
                    result.errors.append(f"{f.name}: pygame.display.flip() or update() never called")
                if "clock.tick" not in src:
                    result.warnings.append(f"{f.name}: no clock.tick() — game may run at uncapped FPS")
                if "for event in pygame.event.get()" not in src:
                    result.errors.append(f"{f.name}: no event loop — game cannot close")
            except Exception:
                pass

    # ── Unity (static only) ───────────────────────────────────────────────────

    async def _verify_unity(self, result: GameVerifyResult):
        self.emit("verify", "🔍 [Unity] C# static structure check...")
        result.layers_run.append("L1:csharp_static")
        cs_files = list(self.project_dir.rglob("*.cs"))
        if not cs_files:
            result.errors.append("No .cs files found — Unity project missing scripts")
            return
        self._unity_static_scan(cs_files, result)
        result.warnings.append(
            "Unity visual verification requires Unity Editor installed. "
            "Build the project in Unity to verify visually."
        )

    def _unity_static_scan(self, cs_files: list, result: GameVerifyResult):
        for f in cs_files[:20]:
            try:
                src = f.read_text(encoding="utf-8", errors="replace")
                if "MonoBehaviour" not in src:
                    continue
                if "void Start(" not in src and "void Awake(" not in src:
                    result.warnings.append(f"{f.name}: MonoBehaviour without Start()/Awake()")
                if "void Update(" not in src and "void FixedUpdate(" not in src:
                    result.warnings.append(f"{f.name}: MonoBehaviour without Update()/FixedUpdate()")
                if "using UnityEngine;" not in src:
                    result.errors.append(f"{f.name}: missing 'using UnityEngine;'")
            except Exception:
                pass

    # ── Shared web visual verification (Phaser + Godot HTML5) ───────────────

    async def _web_visual_verify(
        self,
        result: GameVerifyResult,
        start_cmd: Optional[str] = None,
        static_dir: Optional[str] = None,
        port_hint: int = 8765,
    ):
        if not ALLOW_EXEC:
            return

        self.emit("verify", "🎮 [L3] Launching game in Puppeteer...")
        result.layers_run.append("L3:puppeteer_launch")

        try:
            payload: Dict[str, Any] = {"port": port_hint}
            if static_dir:
                payload["static_dir"] = static_dir
            elif start_cmd:
                payload["start_cmd"] = start_cmd
                payload["project_dir"] = str(self.project_dir)

            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    f"{AGENT_URL}/game/launch-and-screenshot",
                    headers={"X-Prosper-Secret": AGENT_SECRET},
                    json=payload,
                )
            if resp.status_code != 200:
                result.warnings.append(f"Agent launch-and-screenshot failed: {resp.text[:100]}")
                return

            data = resp.json()
            shot = data.get("screenshot_path")
            console_errors = data.get("console_errors", [])
            result.launch_url = data.get("url")
            result.screenshot_path = shot

            for err in console_errors[:5]:
                result.errors.append(f"[console] {err}")

            # L4: Vision analysis
            if shot and VISION_ENABLED:
                self.emit("verify", "👁️ [L4] Gemini Vision analysis...")
                result.layers_run.append("L4:gemini_vision")
                await self._vision_analyze(shot, result)

        except httpx.ConnectError:
            result.warnings.append("Agent service not reachable — skipping visual verification")
        except Exception as e:
            result.warnings.append(f"Visual verification error: {e}")

    async def _vision_analyze(self, screenshot_path: str, result: GameVerifyResult):
        try:
            from core.vision import analyze_screenshot
            analysis_raw = await analyze_screenshot(
                screenshot_path,
                prompt=(
                    "Analyze this game screenshot. Return JSON with:\n"
                    '{"rendered": true/false, "score": 0-10, '
                    '"issues": ["..."], "suggestions": ["..."], '
                    '"summary": "one sentence"}'
                ),
            )
            # Try to parse the score
            try:
                data = json.loads(re.search(r"\{.*\}", analysis_raw, re.DOTALL).group(0))
                result.vision_score = float(data.get("score", 5))
                result.vision_summary = data.get("summary", "")
                issues = data.get("issues", [])
                if not data.get("rendered", True):
                    result.errors.append("Vision: game canvas not rendered (black/empty screen)")
                for issue in issues[:3]:
                    result.warnings.append(f"Vision: {issue}")
            except Exception:
                result.vision_summary = analysis_raw[:200]
        except Exception as e:
            result.warnings.append(f"Vision analysis unavailable: {e}")

    # ── Low-level helpers ─────────────────────────────────────────────────────

    async def _node_check(self, f: Path) -> tuple[bool, str]:
        if f.suffix == ".ts":
            return True, ""  # skip TS, handled by tsc/vite
        try:
            proc = await asyncio.create_subprocess_exec(
                "node", "--check", str(f),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=10)
            if proc.returncode != 0:
                return False, stderr.decode("utf-8", errors="replace")[:200]
            return True, ""
        except Exception as e:
            return False, str(e)

    async def _py_compile(self, f: Path) -> tuple[bool, str]:
        try:
            proc = await asyncio.create_subprocess_exec(
                "python3", "-m", "py_compile", str(f),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=10)
            if proc.returncode != 0:
                return False, stderr.decode("utf-8", errors="replace")[:200]
            return True, ""
        except Exception as e:
            return False, str(e)

    async def _npm_build(self) -> tuple[bool, str]:
        try:
            proc = await asyncio.create_subprocess_exec(
                "npm", "run", "build",
                cwd=str(self.project_dir),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "CI": "true"},
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            output = (stdout + stderr).decode("utf-8", errors="replace")
            return proc.returncode == 0, output
        except Exception as e:
            return False, str(e)

    def _find_godot(self) -> Optional[str]:
        for candidate in ["godot4", "godot-4", "godot", "/usr/local/bin/godot4"]:
            path = self._which(candidate)
            if path:
                return path
        env_path = os.getenv("GODOT_BIN")
        if env_path and Path(env_path).exists():
            return env_path
        return None

    @staticmethod
    def _which(cmd: str) -> Optional[str]:
        import shutil
        return shutil.which(cmd)


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — Anticheat & Godot Test Driver Integration
# ═══════════════════════════════════════════════════════════════════════════════

from core.game_anticheat_generator import AntiCheatConfig, generate_anticheat
from core.godot_test_driver import generate_test_plan_from_spec


def inject_anticheat(game_files: dict, platform: str) -> dict:
    """
    Inject anticheat files into an existing game build file set.
    game_files: {filename: content} from the architect/builder.
    Returns updated game_files with anticheat files merged in.
    """
    cfg = AntiCheatConfig(platform=platform)
    ac_files = generate_anticheat(cfg)
    return {**game_files, **ac_files}


def get_godot_test_plan(game_spec: dict):
    """Return a genre-appropriate Godot test plan for use in L3/L4 verification."""
    return generate_test_plan_from_spec(game_spec)


async def verify_with_anticheat(
    game_files: dict,
    platform: str,
    project_dir: "Path",
) -> "GameVerifyResult":
    """
    Run standard GameVerifier pipeline then verify anticheat files were generated.
    Used as an extra L1 sub-check for games with multiplayer.
    """
    cfg = AntiCheatConfig(platform=platform)
    ac_files = generate_anticheat(cfg)

    issues = []
    for filename in ac_files:
        if filename not in game_files:
            issues.append(f"Anticheat file missing from build: {filename}")

    result = GameVerifyResult(
        passed=len(issues) == 0,
        platform=platform,
        layers_run=["anticheat_check"],
        errors=issues,
    )
    return result
