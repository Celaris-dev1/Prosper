# Quality Control Fix: Preventing Incomplete/Wrong-Platform Games

## Problem Analysis

Build 8f1a5d76 ("Space Defender Wave") demonstrates multiple quality failures:

1. **Platform Mismatch**: User requested "Phaser 3 + JavaScript", got Godot + GDScript
2. **Incomplete Implementation**: Code has placeholder comments (`# Game Over Logic` → `pass`)
3. **Missing Critical Resources**: No `.tscn` scenes, no `project.godot`, can't run
4. **Architecture Confusion**: Backend tools (DesignSubagent) mixed into game runtime
5. **Verification Blind Spots**: L1/L2 checks passed despite game being unplayable

## Root Causes

### 1. No Platform Validation at Decomposition
- `service_decomposer.py` / spec extraction doesn't validate platform choice against user spec
- LLM picks platform based on heuristics, no constraint from user request

### 2. Builder Generates Incomplete Code
- `builder.py` emits code without completeness checks
- Placeholders and TODOs count as "success"
- No validation that critical entry points exist

### 3. Verification Only Checks Syntax/Security
- **L1** (verify_l1.py): liveness (imports resolve, syntax valid)
- **L2** (verify_l2.py): security + tests run
- **Missing**: completeness, platform correctness, runnability

### 4. Gate Approves on L1 Pass
- `gate.py` auto-approves on L1 PASS + L2 ADVISORY_FAIL (soft park)
- No check for "can this actually run?"

## Multi-Layer Fix

### Layer 1: Platform Constraint at Decomposition

**File**: `conductor/spec_extractor.py` or new `conductor/platform_validator.py`

**Add**: Platform validation before decomposition starts

```python
def validate_platform_choice(user_spec: str, proposed_platform: str) -> bool:
    """
    Validate that the decomposer's platform choice matches user constraints.
    
    Returns False if user explicitly requested a platform and decomposer chose differently.
    """
    platform_keywords = {
        "phaser": ["phaser", "phaser 3", "javascript", "web game", "browser"],
        "godot": ["godot", "gdscript"],
        "unity": ["unity", "c#"],
        "roblox": ["roblox", "lua"],
    }
    
    user_lower = user_spec.lower()
    
    # Check if user explicitly requested a platform
    for platform, keywords in platform_keywords.items():
        if any(kw in user_lower for kw in keywords):
            if platform != proposed_platform.lower():
                print(f"[platform_validator] ❌ User requested {platform}, decomposer chose {proposed_platform}")
                return False
    
    return True
```

**Integration point**: Call in `service.py` after decomposition, before queue starts:

```python
# In conductor/service.py, after decompose()
if not validate_platform_choice(project.spec, plan.platform):
    raise ValueError(f"Platform mismatch: user spec implies different platform than {plan.platform}")
```

### Layer 2: Completeness Validation (L1.5)

**File**: New `conductor/verify_completeness.py`

**Purpose**: Check that generated code has critical components, not just syntax

```python
"""
L1.5 Completeness Verification
==============================
Validates that generated code is structurally complete, not just syntactically valid.

Runs AFTER L1 (syntax/imports) but BEFORE L2 (tests/security).

Checks:
- No placeholder implementations (pass, TODO, NotImplementedError)
- Platform-specific entry points exist (main.gd, index.html, etc.)
- Critical game loop components present (player, input, render)
"""

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class CompletenessResult:
    passed: bool
    issues: list[str]
    missing_components: list[str]


def verify_completeness(unit_dir: Path, platform: str, unit_kind: str) -> CompletenessResult:
    """
    Check that a unit's code is structurally complete.
    
    Args:
        unit_dir: Path to unit's output directory
        platform: Target platform (phaser, godot, unity, roblox)
        unit_kind: Unit type (player_controller, combat_system, etc.)
    
    Returns:
        CompletenessResult with pass/fail and specific issues found
    """
    issues = []
    missing = []
    
    # 1. Check for placeholder patterns
    placeholder_issues = _check_placeholders(unit_dir)
    issues.extend(placeholder_issues)
    
    # 2. Check platform-specific entry points
    entry_point_issues = _check_entry_points(unit_dir, platform)
    missing.extend(entry_point_issues)
    
    # 3. Check unit-specific critical components
    component_issues = _check_critical_components(unit_dir, unit_kind, platform)
    missing.extend(component_issues)
    
    passed = len(issues) == 0 and len(missing) == 0
    
    return CompletenessResult(
        passed=passed,
        issues=issues,
        missing_components=missing
    )


def _check_placeholders(unit_dir: Path) -> list[str]:
    """Find placeholder implementations that indicate incomplete code."""
    issues = []
    
    placeholder_patterns = [
        (r'^\s*pass\s*$', 'Empty pass statement'),
        (r'#.*TODO', 'TODO comment'),
        (r'#.*FIXME', 'FIXME comment'),
        (r'#.*placeholder', 'Placeholder comment'),
        (r'raise NotImplementedError', 'NotImplementedError'),
        (r'print\(["\']NOT IMPLEMENTED', 'Not implemented marker'),
    ]
    
    for file_path in unit_dir.rglob('*'):
        if not file_path.is_file():
            continue
        if file_path.suffix not in ['.py', '.js', '.ts', '.gd', '.lua']:
            continue
            
        try:
            content = file_path.read_text()
            lines = content.split('\n')
            
            for i, line in enumerate(lines, 1):
                for pattern, description in placeholder_patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        issues.append(
                            f"{file_path.relative_to(unit_dir)}:{i} - {description}: {line.strip()}"
                        )
        except Exception as e:
            # Skip files we can't read
            continue
    
    return issues


def _check_entry_points(unit_dir: Path, platform: str) -> list[str]:
    """Check that platform-specific entry points exist."""
    missing = []
    
    entry_points = {
        'phaser': ['index.html', 'main.js', 'game.js'],
        'godot': ['project.godot', '*.tscn'],  # At least one scene file
        'unity': ['*.unity', 'Scenes/*.unity'],
        'roblox': ['default.project.json', 'src/init.lua'],
    }
    
    required = entry_points.get(platform.lower(), [])
    
    for pattern in required:
        if '*' in pattern:
            # Glob pattern - check at least one exists
            matches = list(unit_dir.rglob(pattern))
            if not matches:
                missing.append(f"No files matching {pattern} (required for {platform})")
        else:
            # Exact file
            if not (unit_dir / pattern).exists():
                missing.append(f"Missing {pattern} (required for {platform})")
    
    return missing


def _check_critical_components(unit_dir: Path, unit_kind: str, platform: str) -> list[str]:
    """Check that unit has its critical components implemented."""
    missing = []
    
    # Map unit kinds to their critical methods/functions that must exist
    critical_components = {
        'player_controller': {
            'godot': ['_physics_process', '_input'],
            'phaser': ['update', 'create'],
            'unity': ['Update', 'FixedUpdate'],
        },
        'combat_system': {
            'godot': ['take_damage', 'attack'],
            'phaser': ['fire', 'hit'],
            'unity': ['TakeDamage', 'Attack'],
        },
        'enemy_ai': {
            'godot': ['_physics_process', 'take_damage'],
            'phaser': ['update', 'move'],
            'unity': ['Update'],
        },
    }
    
    required_funcs = critical_components.get(unit_kind, {}).get(platform.lower(), [])
    
    if required_funcs:
        # Scan all code files to see if critical functions are defined
        found_funcs = set()
        for file_path in unit_dir.rglob('*'):
            if not file_path.is_file():
                continue
            if file_path.suffix not in ['.py', '.js', '.ts', '.gd', '.lua', '.cs']:
                continue
            
            try:
                content = file_path.read_text()
                for func_name in required_funcs:
                    # Look for function definitions
                    patterns = [
                        rf'\bfunc\s+{func_name}\s*\(',  # GDScript
                        rf'\bfunction\s+{func_name}\s*\(',  # JS
                        rf'\b{func_name}\s*:\s*function',  # JS object method
                        rf'\bdef\s+{func_name}\s*\(',  # Python
                        rf'\bvoid\s+{func_name}\s*\(',  # C#
                    ]
                    if any(re.search(p, content) for p in patterns):
                        found_funcs.add(func_name)
            except Exception:
                continue
        
        for func in required_funcs:
            if func not in found_funcs:
                missing.append(f"Critical function '{func}' not found (required for {unit_kind} on {platform})")
    
    return missing
```

**Integration**: Run in builder after L1 passes, before L2:

```python
# In conductor/builder.py, after L1 verification
from .verify_completeness import verify_completeness

completeness = verify_completeness(unit_dir, plan.platform, unit.id)
if not completeness.passed:
    print(f"[conductor] ⚠️  Unit {unit.id} FAILED completeness check:")
    for issue in completeness.issues:
        print(f"  - {issue}")
    for missing in completeness.missing_components:
        print(f"  - MISSING: {missing}")
    
    # Trigger patch round for completeness issues
    # (similar to L1 patch flow)
```

### Layer 3: End-to-End Playability Check (Integration Pass Enhancement)

**File**: `conductor/integrator.py` enhancement

**Add**: Smoke test that verifies the integrated game can actually launch

```python
def smoke_test_playability(project_dir: Path, platform: str) -> tuple[bool, str]:
    """
    Attempt to verify the integrated game can launch.
    
    For web games: check index.html exists and loads without console errors
    For Godot: check project.godot exists and scene tree is valid
    For Unity: check .unity scene exists
    
    Returns: (success: bool, error_message: str)
    """
    if platform.lower() == 'phaser':
        index = project_dir / 'index.html'
        if not index.exists():
            return False, "Missing index.html - game cannot launch"
        
        # Check index.html references a main game file
        content = index.read_text()
        if 'main.js' not in content and 'game.js' not in content:
            return False, "index.html doesn't reference a main game script"
        
        main_js = project_dir / 'main.js' if (project_dir / 'main.js').exists() else project_dir / 'game.js'
        if not main_js.exists():
            return False, f"Referenced game script {main_js.name} doesn't exist"
        
        return True, ""
    
    elif platform.lower() == 'godot':
        project_godot = project_dir / 'project.godot'
        if not project_godot.exists():
            return False, "Missing project.godot - not a valid Godot project"
        
        # Check at least one .tscn scene exists
        scenes = list(project_dir.rglob('*.tscn'))
        if not scenes:
            return False, "No .tscn scene files found - game has no scenes to run"
        
        # Check project.godot declares a main scene
        content = project_godot.read_text()
        if 'run/main_scene=' not in content:
            return False, "project.godot doesn't declare a main scene"
        
        return True, ""
    
    # Add more platform checks as needed
    return True, ""  # Unknown platform, skip check
```

### Layer 4: Gate Enhancement - Reject Unplayable Games

**File**: `conductor/gate.py`

**Add**: New check in `_verification_ok` that also validates completeness

```python
def _verification_ok(self, result: UnitBuildResult) -> bool:
    """Enhanced verification check including completeness."""
    # Existing L1/L2 checks
    record = getattr(result, "verification_record", None)
    if record is None:
        print(f"[gate] unit {result.unit_id} has no verification record -> not auto-approvable")
        return False
    
    # NEW: Check completeness record
    completeness = getattr(result, "completeness_record", None)
    if completeness is not None and not completeness.passed:
        print(f"[gate] unit {result.unit_id} FAILED completeness check -> not auto-approvable")
        for issue in completeness.issues[:3]:  # Show first 3
            print(f"  - {issue}")
        return False
    
    tier = getattr(result, "tier", None) or getattr(result, "unit_tier", None)
    ok = record.meets_tier(tier) if tier is not None else record.meets_tier(1)
    print(f"[gate] unit {result.unit_id} verification {'meets' if ok else 'does NOT meet'} tier {tier or 1}")
    return ok
```

## Implementation Priority

1. **Immediate (P0)**: Layer 2 - Completeness Validation
   - Catches placeholder code before approval
   - Low risk, high value
   
2. **High (P1)**: Layer 1 - Platform Validation
   - Prevents wrong-platform builds from starting
   - Saves wasted LLM tokens

3. **Medium (P2)**: Layer 4 - Gate Enhancement
   - Ensures gate doesn't auto-approve incomplete units
   
4. **Future (P3)**: Layer 3 - Integration Playability Check
   - End-to-end validation that game actually runs
   - More complex, requires platform-specific tooling

## Testing the Fix

After implementing, test with:

1. **Platform mismatch test**: Request "Phaser 3 + JavaScript platformer", verify it rejects Godot
2. **Placeholder test**: Manually inject a unit with `pass` stubs, verify it fails completeness
3. **Missing entry point test**: Remove index.html from a Phaser build, verify integration fails
4. **Regression test**: Run existing successful builds, verify they still pass

## Metrics to Track

- **Platform mismatch rate**: % of builds where decomposer chose wrong platform
- **Completeness failure rate**: % of units caught by L1.5 completeness check
- **Post-approval defect rate**: % of approved units that are later found incomplete
- **Token waste from wrong platform**: LLM tokens spent on wrong-platform builds

## Long-Term: LLM Prompt Enhancement

Beyond validation, improve the decomposer/builder prompts to reduce errors:

1. **Decomposer**: Add platform constraint to decompose prompt
   ```
   User specification: {spec}
   CONSTRAINT: If user mentions a specific platform (Phaser, Godot, Unity, Roblox),
   you MUST use that platform. Do not substitute alternatives.
   ```

2. **Builder**: Add completeness requirement to emit prompts
   ```
   Generate complete, runnable code. Do not use:
   - Empty pass statements as placeholders
   - TODO/FIXME comments for core logic
   - NotImplementedError for required methods
   
   All critical game loop methods must be fully implemented.
   ```

3. **Integrator**: Add playability requirement
   ```
   The integrated output must be immediately runnable:
   - Web games: include index.html that loads the game
   - Godot: include project.godot and at least one .tscn scene
   - All platforms: include all required entry points
   ```

## Summary

The quality failure in build 8f1a5d76 reveals gaps in our validation pipeline:

- ✅ **L1 (syntax)** works - all code was syntactically valid
- ✅ **L2 (security/tests)** works - security checks ran, tests were generated
- ❌ **Platform validation** missing - wrong platform wasn't caught
- ❌ **Completeness check** missing - placeholder code wasn't caught
- ❌ **Playability validation** missing - missing entry points weren't caught

The fix adds three new validation layers between decomposition and approval, ensuring:
1. Platform matches user request
2. Code is structurally complete
3. Game has all required entry points

This prevents incomplete/wrong-platform builds from consuming tokens and user time.
