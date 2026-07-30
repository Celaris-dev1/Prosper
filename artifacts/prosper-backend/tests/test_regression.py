#!/usr/bin/env python3
"""
test_regression.py — CI Regression Test
Run after every phase to ensure tier 0-1 outputs remain byte-identical.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent.parent / "artifacts" / "prosper-backend"))

GOLDEN_DIR = Path(__file__).parent / "fixtures" / "golden"


def load_golden(name: str) -> dict:
    """Load golden fixture."""
    golden_file = GOLDEN_DIR / f"{name}_plan.json"
    if not golden_file.exists():
        raise FileNotFoundError(f"Golden fixture not found: {golden_file}")
    return json.loads(golden_file.read_text())


def run_conductor_plan(spec_json: dict) -> dict:
    """Run conductor plan and return parsed result."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(spec_json, f)
        temp_spec = f.name

    try:
        workspace = Path("/tmp/prosper_test_ci")
        workspace.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["PROSPER_WORKSPACE"] = str(workspace)

        cmd = [
            sys.executable, "-m", "conductor.cli", "plan",
            temp_spec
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
    finally:
        os.unlink(temp_spec)


def normalize_output(output: str) -> str:
    """Normalize output for comparison (strip timestamps, paths, etc.)."""
    import re
    # Remove file paths that vary
    output = re.sub(r'/tmp/[^\s]+', '/tmp/...', output)
    output = re.sub(r'/workspace[^\s]+', '/workspace/...', output)
    # Remove timestamps
    output = re.sub(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', 'TIMESTAMP', output)
    # Remove memory addresses
    output = re.sub(r'0x[0-9a-f]+', '0x...', output)
    return output


def test_jam_tier_regression():
    """Test that jam-tier (Flappy Bird) output is byte-identical to golden."""
    print("Testing jam-tier regression (Flappy Bird)...")

    golden = load_golden("flappy_bird")

    # Recreate the spec JSON used for golden
    spec_json = {
        "id": "golden_flappy_bird",
        "title": "Flappy Bird",
        "one_liner": "Golden test for flappy_bird",
        "description": "A simple flappy bird clone where the player taps to make a bird fly through pipes.",
        "constraints": [],
        "target_stack": {
            "platform": "phaser+js",
            "genre": "platformer"
        }
    }

    current = run_conductor_plan(spec_json)

    # Compare normalized outputs
    golden_norm = normalize_output(golden["cli_result"]["stdout"])
    current_norm = normalize_output(current["stdout"])

    if golden_norm != current_norm:
        print("❌ REGRESSION DETECTED: Output differs from golden fixture!")
        print("\n--- GOLDEN ---")
        print(golden_norm)
        print("\n--- CURRENT ---")
        print(current_norm)
        print("\n--- DIFF ---")
        import difflib
        for line in difflib.unified_diff(
            golden_norm.splitlines(),
            current_norm.splitlines(),
            fromfile='golden',
            tofile='current',
            lineterm=''
        ):
            print(line)
        return False

    print("✅ Jam-tier output matches golden fixture")
    return True


def test_indie_sp_regression():
    """Test that indie single-player (Fantasy RPG) output is byte-identical to golden."""
    print("Testing indie SP regression (Fantasy RPG)...")

    golden = load_golden("fantasy_rpg")

    spec_json = {
        "id": "golden_fantasy_rpg",
        "title": "Fantasy RPG",
        "one_liner": "Golden test for fantasy_rpg",
        "description": "A single-player fantasy RPG with turn-based combat, exploration, and character progression.",
        "constraints": [],
        "target_stack": {
            "platform": "godot+gdscript",
            "genre": "rpg"
        }
    }

    current = run_conductor_plan(spec_json)

    golden_norm = normalize_output(golden["cli_result"]["stdout"])
    current_norm = normalize_output(current["stdout"])

    if golden_norm != current_norm:
        print("❌ REGRESSION DETECTED: Output differs from golden fixture!")
        print("\n--- GOLDEN ---")
        print(golden_norm)
        print("\n--- CURRENT ---")
        print(current_norm)
        return False

    print("✅ Indie SP output matches golden fixture")
    return True


def main():
    import os
    print("=" * 60)
    print("CI REGRESSION TEST — Tier 0-1 Byte-Identical Check")
    print("=" * 60)

    all_passed = True

    try:
        all_passed &= test_jam_tier_regression()
    except Exception as e:
        print(f"❌ Jam-tier test failed: {e}")
        all_passed = False

    try:
        all_passed &= test_indie_sp_regression()
    except Exception as e:
        print(f"❌ Indie SP test failed: {e}")
        all_passed = False

    print("=" * 60)
    if all_passed:
        print("✅ ALL REGRESSION TESTS PASSED")
        return 0
    else:
        print("❌ REGRESSION TESTS FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())