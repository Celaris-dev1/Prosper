#!/usr/bin/env python3
"""
Phase 0 Regression Guardrail — Run Conductor against three specs and snapshot outputs.
Run this FIRST before any other Phase 1 work.
"""
import asyncio
import json
import os
import sys
import subprocess
import tempfile
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent.parent / "artifacts" / "prosper-backend"))

SPEC_FILES = {
    "flappy_bird": "tests/fixtures/specs/flappy_bird.txt",
    "fantasy_rpg": "tests/fixtures/specs/fantasy_rpg.txt",
    "celaris": "tests/fixtures/specs/celaris.txt",
}

GOLDEN_DIR = Path("tests/fixtures/golden")


async def run_conductor_v2(spec_path: Path, title: str, platform: str, genre: str, multiplayer: bool) -> dict:
    """Run the Conductor v2 API against a spec."""
    import httpx
    from routes.game_conductor_v2 import _conductor_jobs, _run_conductor_v2
    from conductor.decomposer import GameDecomposer

    # We need to run the full pipeline. Let's use the actual API route logic.
    # For Phase 0, we just want to snapshot what the current system produces.

    # Since we don't have a running server, we'll simulate by calling the decomposer directly
    # and then running the build queue. But that's complex.

    # Alternative: Use the CLI
    pass


def run_conductor_cli(spec_path: Path, project_id: str) -> dict:
    """Run conductor CLI plan command and capture output."""
    workspace = Path(os.environ.get("PROSPER_WORKSPACE", "/tmp/prosper_test"))
    workspace.mkdir(parents=True, exist_ok=True)

    # Set up environment
    env = os.environ.copy()
    env["PROSPER_WORKSPACE"] = str(workspace)

    # Run conductor plan
    cmd = [
        sys.executable, "-m", "conductor.cli", "plan",
        str(spec_path)
    ]

    result = subprocess.run(
        cmd,
        cwd=Path(__file__).parent.parent / "artifacts" / "prosper-backend",
        capture_output=True,
        text=True,
        env=env,
        timeout=120
    )

    return {
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }


def main():
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("PHASE 0: REGRESSION GUARDRAIL")
    print("=" * 60)

    for name, spec_path_str in SPEC_FILES.items():
        spec_path = Path(spec_path_str)
        if not spec_path.exists():
            print(f"⚠️  Spec not found: {spec_path}")
            continue

        print(f"\n📋 Processing {name}...")

        # Read spec to determine platform/genre
        spec_text = spec_path.read_text()

        # Extract platform/genre from spec (simple parsing)
        platform = "phaser+js"
        genre = "platformer"
        multiplayer = False

        for line in spec_text.split('\n'):
            if line.strip().startswith('# Platform:'):
                platform = line.split(':', 1)[1].strip()
            elif line.strip().startswith('# Genre:'):
                genre = line.split(':', 1)[1].strip()
            elif line.strip().startswith('# Multiplayer:'):
                multiplayer = line.split(':', 1)[1].strip().lower() == 'true'

        # For now, use the CLI to generate a plan
        # We need a proper spec file in YAML/JSON format for the CLI
        # Let's create a minimal ProjectSpec JSON

        spec_json = {
            "id": f"golden_{name}",
            "title": name.replace('_', ' ').title(),
            "one_liner": f"Golden test for {name}",
            "description": spec_text[:500],
            "constraints": [],
            "target_stack": {
                "platform": platform,
                "genre": genre
            }
        }

        # Write temporary spec file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(spec_json, f)
            temp_spec = f.name

        try:
            # Run conductor plan
            result = run_conductor_cli(Path(temp_spec), f"golden_{name}")

            # Save golden output
            golden_file = GOLDEN_DIR / f"{name}_plan.json"
            golden_data = {
                "spec_name": name,
                "spec_path": str(spec_path),
                "platform": platform,
                "genre": genre,
                "multiplayer": multiplayer,
                "cli_result": result
            }
            golden_file.write_text(json.dumps(golden_data, indent=2))
            print(f"  ✅ Saved golden fixture: {golden_file}")

        finally:
            os.unlink(temp_spec)

    print("\n" + "=" * 60)
    print("PHASE 0 COMPLETE — Golden fixtures saved to tests/fixtures/golden/")
    print("=" * 60)


if __name__ == "__main__":
    main()