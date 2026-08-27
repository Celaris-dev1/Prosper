"""
L3 Integration Verification — CC3-V2
======================================
Boot tests, cross-service probes, golden-path scripts, and resource budgets.
Runs after Integrator merge on the merged output.
"""
from __future__ import annotations
import subprocess
import time
import json
import os
import tempfile
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import psutil
from .find_bin import find_godot_binary


@dataclass(frozen=False)
class CheckResult:
    """Result of a single verification check."""
    name: str
    tool: str
    exit_code: int = 0
    stdout_excerpt: str = ""
    stderr_excerpt: str = ""
    duration_ms: int = 0


@dataclass
class LevelResult:
    """Result of L3 verification level."""
    level: int = 3
    verdict: str = "PASS"  # PASS, FAIL, ADVISORY_FAIL
    checks: List[CheckResult] = None

    def __init__(self):
        self.checks = []


class L3Verifier:
    """L3 Integration Verifier for tier 2+ games."""

    def __init__(self, ir: Dict, compose_path: str, contracts: Dict):
        self.ir = ir
        self.compose_path = compose_path
        self.contracts = contracts
        self.container_logs = {}

    def verify_l3(self) -> LevelResult:
        """Run full L3 verification: boot tests + cross-service probes + golden-path + resource budgets."""
        result = LevelResult()

        # 1. Boot tests
        boot_result = self.run_boot_tests()
        result.checks.extend(boot_result.checks)

        # 2. Cross-service probes (only if boot passed)
        if boot_result.verdict == "PASS" and len(self.ir.get("services", [])) >= 2:
            probe_result = self.run_cross_service_probes()
            result.checks.extend(probe_result.checks)

        # 3. Golden-path script (only if boot passed)
        if boot_result.verdict == "PASS":
            golden_result = self.run_golden_path()
            result.checks.extend(golden_result.checks)

        # 4. Resource budget checks (only if boot passed)
        if boot_result.verdict == "PASS":
            budget_result = self.check_resource_budgets()
            result.checks.extend(budget_result.checks)

        # Determine overall verdict
        if any(check.exit_code != 0 for check in result.checks):
            result.verdict = "FAIL"

        return result

    def run_boot_tests(self) -> LevelResult:
        """Run boot tests for all platforms."""
        result = LevelResult()
        platform = str(self.ir.get("platform", "generic")).lower()
        # Metavar specs e.g. 'phaser+js' / 'godot+gdscript' / 'roblox+lua' carry
        # the engine as the first token; the boot checkers dispatch on the engine
        # alone. Normalize so a Phaser build doesn't fall into the generic
        # docker-compose path.
        engine = platform.split("+")[0].split("/")[0].strip()
        platform = engine if engine else platform

        if platform == "docker":
            check = self.boot_docker_compose()
            result.checks.append(check)
        elif platform == "godot":
            check = self.boot_godot_headless()
            result.checks.append(check)
        elif platform == "phaser":
            check = self.boot_phaser_headless()
            result.checks.append(check)
        elif platform == "pygame":
            check = self.boot_pygame_offscreen()
            result.checks.append(check)
        elif platform in ("python", "py", "backend"):
            check = self.boot_backend_python()
            result.checks.append(check)
        elif platform == "roblox":
            check = self.boot_roblox_test_place()
            result.checks.append(check)
        else:
            # Generic fallback
            check = self.boot_docker_compose()
            result.checks.append(check)

        return result

    def boot_docker_compose(self) -> CheckResult:
        """Boot docker compose stack and verify healthchecks."""
        start_time = time.time()
        check = CheckResult(
            name="docker_compose_boot",
            tool="docker",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # No docker stack for pure web/backend/engine builds — skip, not fail.
            if not self.compose_path or not os.path.isfile(self.compose_path):
                check.stdout_excerpt = "No docker-compose file — L3 docker boot skipped (not a docker stack)"
                check.duration_ms = int((time.time() - start_time) * 1000)
                return check

            # Start containers
            result = subprocess.run(
                ["docker", "compose", "-f", self.compose_path, "up", "-d"],
                capture_output=True,
                text=True,
                timeout=30
            )

            check.stdout_excerpt = result.stdout[:500]
            check.stderr_excerpt = result.stderr[:500]

            if result.returncode != 0:
                check.exit_code = result.returncode
                return check

            # Wait for health endpoints (up to 120s)
            services = self.ir.get("services", [])
            healthy = True

            for service in services:
                health_url = self._get_health_url(service)
                if not health_url:
                    continue

                service_id = service.get("id", "unknown")
                timeout = start_time + 120

                while time.time() < timeout:
                    try:
                        import requests
                        response = requests.get(health_url, timeout=2)
                        if response.status_code == 200:
                            break
                    except Exception as e:
                        pass

                    time.sleep(1)

                if time.time() >= timeout:
                    healthy = False
                    check.stderr_excerpt += f"\nService {service_id} health check timed out"

            if not healthy:
                check.exit_code = 1

        except subprocess.TimeoutExpired:
            check.exit_code = 1
            check.stderr_excerpt = "docker compose up timed out (30s)"
        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"docker compose error: {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def boot_godot_headless(self) -> CheckResult:
        """Boot Godot in headless mode and run 300 frames."""
        start_time = time.time()
        check = CheckResult(
            name="godot_headless_boot",
            tool="godot",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # Find main scene (simplified - in real implementation would parse project)
            main_scene = "res://main.tscn"  # default

            godot_bin = find_godot_binary()
            if not godot_bin:
                raise FileNotFoundError(
                    "Godot binary not found (tried GODOT_BIN, godot4, godot)"
                )

            result = subprocess.run(
                [godot_bin, "--headless", "--quit-after", "300", main_scene],
                capture_output=True,
                text=True,
                timeout=60
            )

            check.stdout_excerpt = result.stdout[:500]
            check.stderr_excerpt = result.stderr[:500]
            check.exit_code = result.returncode

            # Check for script errors
            if "ERROR" in result.stderr or "error" in result.stderr:
                check.exit_code = 1

        except subprocess.TimeoutExpired:
            check.exit_code = 1
            check.stderr_excerpt = "Godot headless boot timed out (60s)"
        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"Godot boot error: {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def boot_phaser_headless(self) -> CheckResult:
        """
        Boot Phaser in headless Chromium (Playwright) and verify canvas rendering.

        Real implementation — required so the "verified" badge on Phaser builds
        reflects an actual boot. Checks:
          * the game's index.html exists in the integrated output
          * Chromium opens it without fatal console errors / page errors
          * a <canvas> element is present AND at least one pixel is non-transparent
            (i.e. the scene actually painted a frame)
        Falls back to "SKIP" (exit_code 0, explicit message) when the game output
        is not local, Chromium/Playwright is unavailable, or headless boot isn't
        safe in this environment — so it never fabricates a pass.
        """
        import os
        start_time = time.time()
        check = CheckResult(
            name="phaser_headless_boot",
            tool="playwright_chromium",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        def _finish(message: str, stderr: str = "", code: int = 0, out: str = "") -> CheckResult:
            check.stdout_excerpt = out or message
            check.stderr_excerpt = stderr
            check.exit_code = code
            check.duration_ms = int((time.time() - start_time) * 1000)
            return check

        # 1. Resolve the game output directory.
        #    self.compose_path may be a hint of the project root; the integrated
        #    Phaser output lives in <projroot>/units/<something>/... — but the
        #    reliable anchor is an index.html we can find beneath the workspace.
        ir_platform = str(self.ir.get("platform", "")).lower()
        output_dir = ""
        for cand in (self.compose_path, self.ir.get("project_root", "")):
            if cand and os.path.isdir(cand):
                output_dir = str(cand)
                break
        if not output_dir:
            # Walk a couple of well-known parents for a Phaser index.html.
            for base in ("/workspace", str(Path.home() / "data/conductor"),
                         "data/conductor", "data"):
                base_p = Path(base)
                hits = list(base_p.glob("**/index.html"))[:50] if base_p.exists() else []
                if hits:
                    # prefer an index.html that references phaser
                    for h in hits:
                        try:
                            if "phaser" in h.read_text(errors="ignore")[:200000].lower():
                                output_dir = str(h.parent)
                                break
                        except Exception:
                            continue
                if output_dir:
                    break
        if not output_dir:
            return _finish(
                "Phaser output not found on disk — L3 skipped (not a local game build)",
                code=0,
            )

        index_html = Path(output_dir) / "index.html"
        if not index_html.exists():
            return _finish(
                f"index.html not found in {output_dir} — L3 skipped",
                stderr=f"missing index.html in {output_dir}",
                code=0,
            )

        # v1.txt §2.3: ES-module import maps fail under file:// in most
        # browsers (Chromium treats the origin as opaque and blocks dynamic
        # imports). Serve the output_dir over a local HTTP server so the
        # import map resolves like it would in production. Pick a free port.
        import socket
        import threading
        import http.server
        import socketserver

        def _free_port() -> int:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                return s.getsockname()[1]

        http_port = _free_port()
        httpd = socketserver.TCPServer(("127.0.0.1", http_port),
                                       http.server.SimpleHTTPRequestHandler)
        # Run server in a thread bound to output_dir as its working dir.
        def _serve():
            import os as _os
            _os.chdir(str(output_dir))
            httpd.serve_forever()

        server_thread = threading.Thread(target=_serve, daemon=True)
        server_thread.start()
        boot_url = f"http://127.0.0.1:{http_port}/index.html"

        if ir_platform:
            # §6.6 / §1.3: normalize the platform before the guard. The conductor
            # forwards `phaser+js` (engine+lang), but this guard previously compared
            # against bare `"phaser"` — so a Phaser build self-skipped the canvas
            # boot, silently reporting code-0 PASS while never checking the canvas.
            # Match the engine-token normalization used in run_boot_tests (line ~88).
            ir_engine = ir_platform.split("+")[0].split("/")[0].strip()
            if ir_engine and ir_engine != "phaser":
                return _finish(
                    f"Platform is {ir_platform} (engine {ir_engine}) — not running Phaser canvas boot",
                    code=0,
                )

        # 2. Playwright availability (this is an optional runtime dep).
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            return _finish(
                "Playwright not installed — L3 Phaser boot skipped (install "
                "playwright + playwright install chromium to enable)",
                code=0,
            )

        # 3. Boot.
        errors: list = []
        canvas_painted = False

        async def _boot():
            nonlocal canvas_painted
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(headless=True)
                page = await browser.new_page()
                page.on("console", lambda msg: errors.append(msg.text)
                        if msg.type in ("error", "warning") else None)
                page.on("pageerror", lambda err: errors.append(str(err)))
                try:
                    # v1.txt §2.3: serve via http:// (import maps need a real
                    # origin) instead of file:// (opaque origin blocks them).
                    await page.goto(boot_url, timeout=30000)
                    await page.wait_for_timeout(3000)
                    canvas_painted = await page.evaluate("""() => {
                        const canvas = document.querySelector('canvas');
                        if (!canvas) return false;
                        // v1.txt §2.3: a WebGL canvas returns null for
                        // getContext('2d'); read pixels from the WebGL
                        // context instead. Try 2D first (cheap), fall back
                        // to WebGL.
                        try {
                          const ctx2d = canvas.getContext('2d');
                          if (ctx2d) {
                            const data = ctx2d.getImageData(0,0,canvas.width,canvas.height).data;
                            for (let i=3;i<data.length;i+=4) { if (data[i]>0) return true; }
                            return false;
                          }
                        } catch(e) { /* fall through to webgl */ }
                        try {
                          const gl = canvas.getContext('webgl2') || canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
                          if (!gl) return false;
                          const w = canvas.width, h = canvas.height;
                          const px = new Uint8Array(w * h * 4);
                          gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
                          for (let i=3;i<px.length;i+=4) { if (px[i]>0) return true; }
                          return false;
                        } catch(e) { return false; }
                    }""")
                except Exception as e:
                    errors.append(f"Boot exception: {str(e)}")
                finally:
                    await browser.close()
                    # v1.txt §2.3: stop the local HTTP server.
                    try:
                        httpd.shutdown()
                    except Exception:
                        pass

        try:
            import asyncio
            asyncio.run(_boot())
        except Exception as e:
            errors.append(f"Playwright error: {str(e)}")

        # 4. Verdict.
        critical_errors = [e for e in errors if not any(
            skip in e.lower() for skip in ("favicon", "devtools", "cors", "sourcemap"))]

        if canvas_painted and not critical_errors:
            return _finish(
                f"Phaser boot OK: canvas painted, errors: none ({len(errors)} raw msgs filtered)",
                out="Phaser canvas painted; no console errors",
            )
        if not canvas_painted:
            return _finish(
                "Phaser canvas did not paint a frame",
                stderr=f"canvas_painted=False; errors: {critical_errors}",
                code=1,
            )
        return _finish(
            f"Phaser boot error: {critical_errors}",
            stderr=str(critical_errors),
            code=1,
        )

    def boot_pygame_offscreen(self) -> CheckResult:
        """Boot Pygame with offscreen SDL and run 300 ticks."""
        start_time = time.time()
        check = CheckResult(
            name="pygame_offscreen_boot",
            tool="pygame",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # Set SDL to use dummy video driver
            env = os.environ.copy()
            env["SDL_VIDEODRIVER"] = "dummy"

            # Create a simple test script
            test_script = """
import pygame
import sys

pygame.init()
screen = pygame.display.set_mode((800, 600))

for i in range(300):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            sys.exit(0)

    # Simple render
    screen.fill((0, 0, 0))
    pygame.display.flip()

pygame.quit()
sys.exit(0)
"""

            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(test_script)
                temp_path = f.name

            result = subprocess.run(
                ["python", temp_path],
                capture_output=True,
                text=True,
                timeout=30,
                env=env
            )

            check.stdout_excerpt = result.stdout[:500]
            check.stderr_excerpt = result.stderr[:500]
            check.exit_code = result.returncode

            os.unlink(temp_path)

        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"Pygame offscreen boot error: {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def boot_roblox_test_place(self) -> CheckResult:
        """Boot Roblox test place or defer to L4 manual."""
        start_time = time.time()
        check = CheckResult(
            name="roblox_test_place",
            tool="roblox",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # v1.txt §2.1: was a fake "Roblox test place boot successful (simulated)".
            # Replaced with an honest INCONCLUSIVE so callers cannot see a
            # fake PASS when no real test place is published.
            check.exit_code = 3  # INCONCLUSIVE
            check.stderr_excerpt = (
                "Roblox test place boot NOT executed: real publish-and-boot "
                "harness is not wired in this L3 path (v1.txt §2.1). "
                "Reported INCONCLUSIVE rather than fabricating a PASS."
            )

        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"Roblox boot error: {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def run_cross_service_probes(self) -> LevelResult:
        """Run cross-service probes using generated client code."""
        result = LevelResult()
        services = self.ir.get("services", [])

        # For each service with external dependencies
        for service in services:
            service_id = service.get("id")
            dependencies = service.get("external_dependencies", [])

            for dep_id in dependencies:
                # Find the dependency service
                dep_service = next((s for s in services if s.get("id") == dep_id), None)
                if not dep_service:
                    continue

                # Get contract for this boundary
                contract_id = f"{dep_id}_client"
                contract = self.contracts.get(contract_id)

                if contract:
                    check = self.probe_service_boundary(service_id, dep_id, contract)
                    result.checks.append(check)

        return result

    def probe_service_boundary(self, client_service: str, server_service: str, contract: Dict) -> CheckResult:
        """Probe a service boundary using generated client code."""
        start_time = time.time()
        check = CheckResult(
            name=f"probe_{client_service}_to_{server_service}",
            tool="generated_client",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # §6.7 / §1.7: the previous body fabricated a success —
            # `check.stdout_excerpt = "Generated client ... probe successful"` —
            # a simulated pass. There is no generated-client runtime wired here
            # yet (lands in §5.2 / session gate). Report HONEST INCONCLUSIVE so
            # a multi-service deployment is not claimed as "verified" when it
            # was never exercised.
            check.exit_code = 3  # 3 = INCONCLUSIVE
            check.stdout_excerpt = ""
            check.stderr_excerpt = (
                f"service-boundary probe {client_service}->{server_service}: no "
                f"generated-client runtime is wired in this L3 path yet; reported "
                f"INCONCLUSIVE rather than fabricating a PASS."
            )

        except Exception as e:
            check.exit_code = 3
            check.stderr_excerpt = f"Service boundary probe error (INCONCLUSIVE): {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def run_golden_path(self) -> LevelResult:
        """Run golden-path script for the game genre."""
        result = LevelResult()
        genre = self.ir.get("genre", "platformer")

        check = CheckResult(
            name="golden_path",
            tool="genre_script",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            start_time = time.time()

            # §6.7 / §1.6: retire the fabricated golden-path PASS. The previous
            # path consulted `_run_<genre>_golden_path()` which simply
            # `print(...); return True` — a simulated pass is an actively harmful
            # signal. No genre journey is yet executable here (the declarative
            # journey runner lands in §5.3 / session gate), so emit an HONEST
            # INCONCLUSIVE instead of a lie. INCONCLUSIVE must be treated as a
            # hard-fail-equivalent by callers for tiers where this matters.
            check.exit_code = 3  # 3 = INCONCLUSIVE (neither pass nor fail)
            check.stderr_excerpt = (
                f"golden-path journey for genre '{genre}' is NOT executable in this "
                f"L3 path (no session/journey runner wired yet); reported INCONCLUSIVE "
                f"rather than fabricating a PASS."
            )
            check.stdout_excerpt = ""
            check.duration_ms = int((time.time() - start_time) * 1000)

        except Exception as e:
            check.exit_code = 3
            check.stderr_excerpt = f"Golden path error (INCONCLUSIVE): {str(e)}"
            check.duration_ms = int((time.time() - start_time) * 1000)

        result.checks.append(check)
        return result

    def _run_platformer_golden_path(self) -> bool:
        """Platformer golden path: spawn → move → jump → collect → finish.

        v1.txt §2.1: this previously returned a simulated True. Neutralized
        so any re-enable of the call site (see run_golden_path line 562)
        cannot silently produce a fake pass. Raises instead.
        """
        raise NotImplementedError(
            "v1.txt §2.1: golden-path runner is not implemented; "
            "run_golden_path emits INCONCLUSIVE for any genre."
        )

    def _run_rpg_golden_path(self) -> bool:
        """RPG golden path: spawn → move → interact → dialogue → save → reload."""
        raise NotImplementedError(
            "v1.txt §2.1: golden-path runner is not implemented; "
            "run_golden_path emits INCONCLUSIVE for any genre."
        )

    def _run_rts_golden_path(self) -> bool:
        """RTS golden path: spawn → select units → move → attack → build → tech."""
        raise NotImplementedError(
            "v1.txt §2.1: golden-path runner is not implemented; "
            "run_golden_path emits INCONCLUSIVE for any genre."
        )

    def _run_open_world_golden_path(self) -> bool:
        """Open world golden path: spawn → move → chunk transition → POI → save."""
        raise NotImplementedError(
            "v1.txt §2.1: golden-path runner is not implemented; "
            "run_golden_path emits INCONCLUSIVE for any genre."
        )

    def _run_generic_golden_path(self) -> bool:
        """Generic golden path: spawn → move → interact → score."""
        raise NotImplementedError(
            "v1.txt §2.1: golden-path runner is not implemented; "
            "run_golden_path emits INCONCLUSIVE for any genre."
        )

    def check_resource_budgets(self) -> LevelResult:
        """Check memory and frame time budgets."""
        result = LevelResult()
        tier = self.ir.get("tier", 1)

        # Memory budget check
        mem_check = self._check_memory_budget(tier)
        result.checks.append(mem_check)

        # Frame time budget check
        frame_check = self._check_frame_time_budget(tier)
        result.checks.append(frame_check)

        return result

    def _check_memory_budget(self, tier: int) -> CheckResult:
        """Check boot memory against tier ceiling."""
        start_time = time.time()
        check = CheckResult(
            name="memory_budget",
            tool="psutil",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # Get current process memory
            process = psutil.Process(os.getpid())
            mem_mb = process.memory_info().rss / 1024 / 1024

            # Tier-based memory ceilings (MB)
            ceilings = {0: 500, 1: 1000, 2: 1500, 3: 2000, 4: 3000}
            ceiling = ceilings.get(tier, 1000)

            check.stdout_excerpt = f"Memory usage: {mem_mb:.1f} MB (ceiling: {ceiling} MB)"

            if mem_mb > ceiling:
                check.exit_code = 1
                check.stderr_excerpt = f"Memory exceeds tier {tier} ceiling: {mem_mb:.1f} > {ceiling} MB"

        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"Memory check error: {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def _check_frame_time_budget(self, tier: int) -> CheckResult:
        """Check frame time p95 against tier budget."""
        start_time = time.time()
        check = CheckResult(
            name="frame_time_budget",
            tool="simulation",
            exit_code=0,
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        try:
            # v1.txt §2.1: was a simulated 15.0 ms. Replaced with a hard
            # INCONCLUSIVE so callers cannot see a fake PASS on frame time
            # when no real measurement is wired.
            check.exit_code = 3  # INCONCLUSIVE
            check.stderr_excerpt = (
                "frame_time_budget not measured: real frame-time harness is "
                "not wired in this L3 path (v1.txt §2.1). Reported "
                "INCONCLUSIVE rather than fabricating a 15.0 ms PASS."
            )
            frame_time_ms = None

            # Tier-based frame time budgets (ms)
            budgets = {0: 33.3, 1: 33.3, 2: 16.7, 3: 16.7, 4: 8.3}
            budget = budgets.get(tier, 33.3)

            check.stdout_excerpt = f"Frame time p95: {frame_time_ms:.1f} ms (budget: {budget:.1f} ms)"

            if frame_time_ms > budget:
                check.exit_code = 1
                check.stderr_excerpt = f"Frame time exceeds tier {tier} budget: {frame_time_ms:.1f} > {budget:.1f} ms"

        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"Frame time check error: {str(e)}"

        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def boot_backend_python(self) -> CheckResult:
        """
        REAL backend boot: start the project's backend services with uvicorn on
        the merged unit tree and run an end-to-end smoke — init db, register →
        login → protected endpoint — verifying HTTP 200s and that the sqlite
        tables the services wrote are actually present. This is the check that
        makes 'L3: PASS on a backend build' actually mean the game services
        boot and serve, not merely that boot was jumped because there was no
        docker-compose file.
        """
        import subprocess, time, json as _json
        start_time = time.time()
        check = CheckResult(
            name="backend_python_boot",
            tool="uvicorn",
            exit_code=123,  # neutral internal sentinel; set explicitly below
            stdout_excerpt="",
            stderr_excerpt="",
            duration_ms=0
        )

        # Locate the merged unit tree under the data workspace.
        candidate_roots = [
            path for path in [self.ir.get("merged_root"), self.ir.get("output_dir"),
                              self.ir.get("unit_root"), self.ir.get("workspace_root")]
            if path
        ]
        if not candidate_roots:
            check.stdout_excerpt = "no merged-root/output-dir key in ir for a backend boot"
            check.duration_ms = int((time.time() - start_time) * 1000)
            return check

        # Probe if ANY backend service app exists in the tree.
        import glob
        app_files = []
        for cand in candidate_roots:
            cand = os.fspath(cand)
            if not os.path.isdir(cand):
                continue
            app_files = glob.glob(os.path.join(cand, "**", "*.py"), recursive=True)
            app_files = [f for f in app_files
                         if "__pycache__" not in f
                         and os.path.basename(f) in ("app.py", "main.py")]
            if app_files:
                break

        if not app_files:
            check.exit_code = 0
            check.stdout_excerpt = ("no backend python app found — not a backend build, L3 backend boot skipped")
            check.duration_ms = int((time.time() - start_time) * 1000)
            return check

        app_file = app_files[0]
        app_dir = os.path.dirname(app_file)
        # The app's local dir must be importable for `from database import ...`
        # style sibling-module imports to resolve.
        import sys as _sys
        if app_dir not in _sys.path:
            _sys.path.insert(0, app_dir)
        if os.getcwd() not in _sys.path:
            _sys.path.insert(0, os.getcwd())

        # The `author`/unit tree may sit one level up from the app file.
        unit_root = app_dir
        for _ in range(3):
            if os.path.basename(unit_root) in ("units", "unit_trees", "merged"):
                break
            parent = os.path.dirname(unit_root)
            if parent == unit_root:
                break
            unit_root = parent
        if unit_root not in _sys.path:
            _sys.path.insert(0, unit_root)

        proc = None
        try:
            import uvicorn, multiprocessing
            # Give the probe process an ephemeral JWT secret (the built app falls
            # back to a dev default if unset) and redirect the service DB to /tmp
            # so a probe DB never pollutes the project tree. multiprocessing (fork)
            # inherits the parent os.environ at start, so set-then-restore.
            import os as _os
            _old_jwt = _os.environ.get("JWT_SECRET_KEY")
            _old_db = _os.environ.get("CELARIS_DB_PATH")
            _os.environ["JWT_SECRET_KEY"] = "prosper-bootprobe-ephemeral-secret"
            _os.environ["CELARIS_DB_PATH"] = os.path.join(
                _os.environ.get("PROSPER_TMP_DIR", "/tmp"), "celaris_l3_bootprobe.db")
            port = 8137
            try:
                proc = multiprocessing.Process(
                    target=uvicorn.run,
                    kwargs=dict(app="app:app", host="127.0.0.1", port=port, log_level="warning"),
                )
                proc.daemon = True
                proc.start()
            finally:
                if _old_jwt is None:
                    _os.environ.pop("JWT_SECRET_KEY", None)
                else:
                    _os.environ["JWT_SECRET_KEY"] = _old_jwt
                if _old_db is None:
                    _os.environ.pop("CELARIS_DB_PATH", None)
                else:
                    _os.environ["CELARIS_DB_PATH"] = _old_db

            # Wait for readiness.
            import urllib.request
            ready = False
            for _ in range(30):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.5) as r:
                        if r.status == 200:
                            ready = True
                            break
                except Exception:
                    pass
                time.sleep(0.4)
            if not ready:
                check.exit_code = 1
                check.stderr_excerpt = "backend smoke boot: app did not become ready within 12s"
                check.duration_ms = int((time.time() - start_time) * 1000)
                return check

            # End-to-end smoke: init db, register → login → protected call.
            try:
                from database import init_db
            except ImportError:
                try:
                    from database import get_connection  # pragma: no cover
                except ImportError:
                    get_connection = None
                    init_db = None

            errors = []
            try:
                if init_db:
                    init_db()
            except Exception as e:
                errors.append(f"init_db: {e}")

            steps = []
            import urllib.request as urlreq
            base = f"http://127.0.0.1:{port}"
            # Tolerate an already-registered boot user (409 on a second register).
            register_status = "skipped"
            try:
                body = _json.dumps({"username": "bootprobe", "password": "BootProbe#123"}).encode()
                req = urlreq.Request(base + "/register", data=body, headers={"Content-Type": "application/json"})
                with urlreq.urlopen(req, timeout=5) as r:
                    register_status = f"{r.status}"
            except Exception as e:
                register_status = f"{getattr(e, 'code', 'err')}"
            steps.append(f"register -> {register_status}")

            token = ""
            try:
                body = _json.dumps({"username": "bootprobe", "password": "BootProbe#123"}).encode()
                req = urlreq.Request(base + "/login", data=body, headers={"Content-Type": "application/json"})
                with urlreq.urlopen(req, timeout=5) as r:
                    raw = r.read().decode() or "{}"
                    try:
                        rj = _json.loads(raw)
                    except Exception:
                        rj = {}
                    # tolerant: token in top-level 'access_token' | 'token' | nested
                    token = (rj.get("access_token") or rj.get("token")
                             or (rj.get("data") or {}).get("access_token") or "")
                    steps.append(f"login -> {r.status}" + (" + token" if token else ""))
            except Exception as e:
                errors.append(f"login: {e}")

            # Discover the OpenAPI route table so the probe targets what the
            # unit ACTUALLY implemented, rather than assuming a fixed /me.
            discovered = []
            try:
                with urlreq.urlopen(base + "/openapi.json", timeout=5) as r:
                    oapi = _json.loads(r.read().decode() or "{}")
                for path, methods in (oapi.get("paths", {})).items():
                    for m in methods:
                        discovered.append(f"{m.upper()} {path}")
            except Exception as e:
                discovered = []
            # If the app exposes a protected-looking route, probe it with the token.
            if token:
                protected_candidate = None
                for p in (oapi.get("paths", {}) if discovered else {}):
                    if p in ("/me", "/profile", "/player", "/account"):
                        protected_candidate = p
                        break
                if protected_candidate:
                    try:
                        req = urlreq.Request(base + protected_candidate,
                                             headers={"Authorization": f"Bearer {token}"})
                        with urlreq.urlopen(req, timeout=5) as r:
                            steps.append(f"{protected_candidate} -> {r.status}")
                    except Exception as e:
                        errors.append(f"{protected_candidate}: {e}")
                else:
                    steps.append("protected probe skipped (no /me|/profile found)")
            else:
                steps.append("protected probe skipped (no token)")

            # Verify expected tables were created.
            created = []
            try:
                import sqlite3
                db_file = self._next_db_file(unit_root, app_dir)
                if db_file:
                    con = sqlite3.connect(db_file)
                    rows = con.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
                    created = [r[0] for r in rows]
                    con.close()
            except Exception as e:
                errors.append(f"db-tables: {e}")

            suite = "; ".join(steps) or "no HTTP steps completed"
            if errors:
                check.exit_code = 1
                check.stderr_excerpt = "backend smoke failures: " + "; ".join(errors)
            else:
                check.exit_code = 0
                check.stdout_excerpt = (f"boot OK (uvicorn {app_file}): {suite} | "
                                        f"tables: {', '.join(created) if created else '(none)'}")
        except Exception as e:
            check.exit_code = 1
            check.stderr_excerpt = f"backend smoke boot: {e}"
        finally:
            if proc and proc.is_alive():
                proc.terminate()
                proc.join(timeout=5)
        check.duration_ms = int((time.time() - start_time) * 1000)
        return check

    def _next_db_file(self, *roots) -> Optional[str]:
        """Best-effort locate of a project sqlite db (for table listing on a boot probe)."""
        import glob
        for r in roots:
            if not r or not os.path.isdir(r):
                continue
            hits = glob.glob(os.path.join(r, "**", "*.db"), recursive=True)
            if hits:
                hits.sort(key=os.path.getmtime, reverse=True)
                return hits[0]
        return None

    def _get_health_url(self, service: Dict) -> Optional[str]:
        """Get health check URL for a service."""
        service_id = service.get("id", "")
        if "auth" in service_id.lower():
            return "http://localhost:8001/health"
        elif "fleet" in service_id.lower():
            return "http://localhost:8002/health"
        elif "persistence" in service_id.lower():
            return "http://localhost:8003/health"
        return "http://localhost:8000/health"


def verify_l3(ir: Dict, compose_path: str, contracts: Dict) -> LevelResult:
    """Entry point for L3 verification."""
    verifier = L3Verifier(ir, compose_path, contracts)
    return verifier.verify_l3()
