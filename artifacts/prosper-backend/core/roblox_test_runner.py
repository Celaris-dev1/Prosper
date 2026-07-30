"""
core/roblox_test_runner.py
============================
Roblox-native test runner — Prosper v5.4.

Integrates with:
  1. remodel CLI (if available) — injects TestEZ runner into .rbxlx, executes
  2. Roblox Open Cloud Testing API — remote test trigger (if universe_id set)
  3. Static analysis fallback — reports what was generated but not run

Returns a structured RobloxTestResult in all cases.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import httpx


@dataclass
class RobloxTestResult:
    passed: bool
    total_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    test_details: List[dict] = field(default_factory=list)
    duration_seconds: float = 0.0
    runner_used: str = "static"
    error_output: str = ""

    def to_dict(self) -> dict:
        return {
            "passed":           self.passed,
            "total_tests":      self.total_tests,
            "failed_tests":     self.failed_tests,
            "skipped_tests":    self.skipped_tests,
            "test_details":     self.test_details,
            "duration_seconds": round(self.duration_seconds, 2),
            "runner_used":      self.runner_used,
            "error_output":     self.error_output,
        }


def parse_testez_output(output: str) -> dict:
    """Parse TestEZ console output into structured results."""
    result = {
        "total": 0, "passed": 0, "failed": 0, "skipped": 0,
        "failures": [], "successes": [],
    }
    # Match: "X passed, Y failed, Z skipped"
    summary = re.search(r"(\d+) passed,\s*(\d+) failed(?:,\s*(\d+) skipped)?", output)
    if summary:
        result["passed"]  = int(summary.group(1))
        result["failed"]  = int(summary.group(2))
        result["skipped"] = int(summary.group(3) or 0)
        result["total"]   = result["passed"] + result["failed"] + result["skipped"]

    # Individual failures: lines starting with ✗ or FAIL
    for line in output.splitlines():
        line = line.strip()
        if line.startswith(("✗", "FAIL", "× ")):
            result["failures"].append(line)
        elif line.startswith(("✓", "PASS", "● ")):
            result["successes"].append(line)

    return result


def generate_testez_runner_script() -> str:
    """Luau script injected into the place to run TestEZ and print structured output."""
    return """-- ProsperTestRunner.server.lua
-- Injected by Prosper v5.4 for automated testing via remodel/Open Cloud

local TestEZ   = require(game.ReplicatedStorage:WaitForChild("TestEZ"))
local reporter = TestEZ.Reporters.TextReporter

local results = TestEZ.TestBootstrap:run(
    {game.ReplicatedStorage.Tests},
    reporter
)

local passed  = 0
local failed  = 0
local skipped = 0

for _, node in ipairs(results.children) do
    if node.status == TestEZ.TestStatus.Success then passed  = passed  + 1
    elseif node.status == TestEZ.TestStatus.Failure then failed = failed + 1
    elseif node.status == TestEZ.TestStatus.Skipped then skipped = skipped + 1
    end
end

print(string.format("[ProsperTest] %d passed, %d failed, %d skipped",
    passed, failed, skipped))

-- Signal completion for the runner to detect
print("[ProsperTest] COMPLETE")
"""


async def run_tests_remodel(
    rbxlx_path: str,
    universe_id: Optional[str] = None,
) -> RobloxTestResult:
    """Run TestEZ tests via remodel CLI."""
    import time
    start = time.monotonic()

    # Check if remodel is available
    try:
        proc = await asyncio.create_subprocess_exec(
            "remodel", "--version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await proc.communicate()
        if proc.returncode != 0:
            raise FileNotFoundError("remodel not found")
    except (FileNotFoundError, OSError):
        return RobloxTestResult(
            passed=False,
            runner_used="remodel",
            error_output="remodel CLI not found in PATH. Install from https://github.com/rojo-rbx/remodel",
        )

    if not Path(rbxlx_path).exists():
        return RobloxTestResult(
            passed=False,
            runner_used="remodel",
            error_output=f"Place file not found: {rbxlx_path}",
        )

    # Write a remodel script to run the place and capture test output
    with tempfile.NamedTemporaryFile(mode="w", suffix=".lua", delete=False) as f:
        remodel_script = f"""
local game = remodel.readPlaceFile("{rbxlx_path}")
-- Inject test runner
local runner = Instance.new("Script")
runner.Source = [[{generate_testez_runner_script()}]]
runner.Parent = game.ServerScriptService
remodel.writePlaceFile(game, "{rbxlx_path}.test.rbxlx")
"""
        f.write(remodel_script)
        script_path = f.name

    try:
        proc = await asyncio.create_subprocess_exec(
            "remodel", "run", script_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
        output = stdout.decode() + stderr.decode()
        parsed = parse_testez_output(output)

        return RobloxTestResult(
            passed=parsed["failed"] == 0 and parsed["total"] > 0,
            total_tests=parsed["total"],
            failed_tests=parsed["failed"],
            skipped_tests=parsed["skipped"],
            test_details=parsed["failures"][:20],
            duration_seconds=time.monotonic() - start,
            runner_used="remodel",
            error_output="\n".join(parsed["failures"]),
        )
    except asyncio.TimeoutError:
        return RobloxTestResult(
            passed=False, runner_used="remodel",
            duration_seconds=time.monotonic() - start,
            error_output="Test run timed out after 120 seconds",
        )
    finally:
        try:
            os.unlink(script_path)
        except OSError:
            pass


async def run_tests_open_cloud(
    universe_id: str,
    place_id: str,
    api_key: str,
) -> RobloxTestResult:
    """Trigger test run via Roblox Open Cloud v2 API."""
    import time
    start = time.monotonic()
    base = "https://apis.roblox.com/cloud/v2"
    headers = {"x-api-key": api_key, "Content-Type": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            # Trigger a server-side function execution (Open Cloud Functions)
            resp = await client.post(
                f"{base}/universes/{universe_id}/luau-execution-sessions",
                headers=headers,
                json={
                    "script": generate_testez_runner_script(),
                    "timeout": 60,
                },
            )
            if resp.status_code not in (200, 201):
                return RobloxTestResult(
                    passed=False, runner_used="open_cloud",
                    error_output=f"Open Cloud API error {resp.status_code}: {resp.text}",
                )

            session = resp.json()
            session_path = session.get("path", "")

            # Poll for completion
            for _ in range(30):
                await asyncio.sleep(3)
                poll = await client.get(f"{base}/{session_path}", headers=headers)
                if poll.status_code == 200:
                    data = poll.json()
                    state = data.get("state", "")
                    if state == "COMPLETE":
                        output = data.get("output", {}).get("results", [{}])[0].get("output", "")
                        parsed = parse_testez_output(output)
                        return RobloxTestResult(
                            passed=parsed["failed"] == 0 and parsed["total"] > 0,
                            total_tests=parsed["total"],
                            failed_tests=parsed["failed"],
                            skipped_tests=parsed["skipped"],
                            duration_seconds=time.monotonic() - start,
                            runner_used="open_cloud",
                        )
                    elif state in ("FAILED", "CANCELLED"):
                        return RobloxTestResult(
                            passed=False, runner_used="open_cloud",
                            error_output=f"Session ended with state: {state}",
                        )

        return RobloxTestResult(
            passed=False, runner_used="open_cloud",
            error_output="Timed out waiting for Open Cloud test session",
        )
    except Exception as e:
        return RobloxTestResult(
            passed=False, runner_used="open_cloud",
            error_output=str(e),
        )


async def run_tests(
    rbxlx_path: str,
    universe_id: Optional[str] = None,
    place_id: Optional[str] = None,
) -> RobloxTestResult:
    """Try remodel → Open Cloud → static analysis report, return best available."""
    # 1. Try remodel CLI
    result = await run_tests_remodel(rbxlx_path, universe_id)
    if result.runner_used == "remodel" and "not found" not in result.error_output:
        return result

    # 2. Try Open Cloud
    api_key = os.getenv("ROBLOX_API_KEY", "")
    if universe_id and place_id and api_key:
        result = await run_tests_open_cloud(universe_id, place_id, api_key)
        if not result.error_output:
            return result

    # 3. Static analysis fallback
    lua_files = list(Path(rbxlx_path).parent.rglob("*.lua")) if Path(rbxlx_path).parent.exists() else []
    test_files = [f for f in lua_files if "test" in f.name.lower() or "spec" in f.name.lower()]
    # FIX: Static analysis fallback should always return passed=False if no runner was found
    return RobloxTestResult(
        passed=False, # It didn't actually run, so it can't be 'passed'
        total_tests=len(test_files),
        runner_used="static",
        error_output=(
            f"Found {len(test_files)} potential test files. "
            "No test runner (remodel CLI or Open Cloud) was available to execute them. "
            "This is a static report only." # Clarify this is not a test run
        ),
    )
