# Gameplay Quality Metrics - Per Build Size

## Problem Statement

Build 8f1a5d76 ("Space Defender Wave") technically passed all checks but was unplayable. Even if we fix technical completeness, we need to validate **actual game quality** relative to build complexity:

- **Small builds** (1-3 units): Should have basic playable loop
- **Medium builds** (4-6 units): Should have core mechanics + progression
- **Large builds** (7+ units): Should have polished gameplay + content variety

Currently we have NO validation that the game delivers quality proportional to its scope.

## Quality Tiers by Build Size

### Tier 1: Small Build (1-3 units)
**Scope**: Proof of concept, mechanic demo
**Expected Quality**:
- ✅ One core gameplay loop works (move → shoot → hit → feedback)
- ✅ Player can interact with game world
- ✅ Win/lose condition exists
- ✅ Basic visual/audio feedback on actions
- ❌ No progression/content variety expected
- ❌ Balance/polish not required

**Example**: Single-screen shooter - player moves, shoots, enemies appear, score tracks

### Tier 2: Medium Build (4-6 units)
**Scope**: Full game with progression
**Expected Quality**:
- ✅ Multiple interconnected mechanics (movement + combat + progression)
- ✅ Content progression (levels, waves, unlocks)
- ✅ Player progression/growth system
- ✅ Tuned difficulty curve
- ✅ Juice/polish on core actions (particles, screenshake, sound)
- ❌ Deep meta-systems not required
- ❌ Extensive content not required

**Example**: Wave-based shooter - player upgrades, enemies scale, power-ups appear, difficulty increases

### Tier 3: Large Build (7+ units)
**Scope**: Feature-complete game with depth
**Expected Quality**:
- ✅ Deep interconnected systems (economy + combat + progression + meta)
- ✅ Substantial content variety (multiple enemy types, weapons, levels)
- ✅ Balanced economy/progression
- ✅ High polish (VFX, SFX, transitions, UI feedback)
- ✅ Replay value (randomization, unlocks, challenges)
- ✅ Tutorial/onboarding

**Example**: Full roguelike - multiple characters, procedural levels, item synergies, meta-progression

## Quality Validation Framework

### Layer 1: Feature Coverage Check

**When**: After integration pass
**Purpose**: Verify requested features are actually implemented

```python
"""
Feature Coverage Validation
===========================
Compares user spec against delivered game to detect missing features.
"""

from dataclasses import dataclass
from typing import List
import re


@dataclass
class FeatureCoverage:
    requested_features: List[str]
    implemented_features: List[str]
    missing_features: List[str]
    coverage_percent: float
    quality_tier: str  # "minimal", "acceptable", "complete"


def extract_requested_features(user_spec: str) -> List[str]:
    """
    Parse user spec to extract explicit feature requests.
    
    Example spec: "Space shooter with wave-based enemies, power-ups, player ship 
                   with three lives, score tracking, and progressive difficulty"
    
    Returns: ["wave-based enemies", "power-ups", "three lives", "score tracking", 
              "progressive difficulty"]
    """
    features = []
    
    # Common feature patterns
    patterns = [
        r'with ([\w\s-]+?)(?:,|\band\b|$)',  # "with X" or "with X and Y"
        r'([\w\s-]+?) system',  # "progression system"
        r'player (?:can|should) ([\w\s]+)',  # "player can jump"
        r'includes? ([\w\s,]+)',  # "includes enemies, bosses"
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, user_spec, re.IGNORECASE)
        for match in matches:
            # Clean up and split on commas/and
            parts = re.split(r',|\band\b', match)
            features.extend([p.strip() for p in parts if p.strip()])
    
    return list(set(features))  # Deduplicate


def detect_implemented_features(project_dir, platform: str) -> List[str]:
    """
    Scan generated code to detect what features were actually implemented.
    
    Looks for:
    - Function/class names indicating features (spawn_powerup, wave_manager)
    - Variable names (lives, score, difficulty_level)
    - Comments explicitly stating features
    """
    implemented = set()
    
    # Feature indicators to search for
    indicators = {
        'power-ups': ['powerup', 'power_up', 'pickup', 'boost'],
        'lives system': ['lives', 'life_count', 'player_health', 'respawn'],
        'score tracking': ['score', 'points', 'highscore', 'high_score'],
        'wave system': ['wave', 'spawn_wave', 'wave_manager', 'current_wave'],
        'difficulty scaling': ['difficulty', 'scale_difficulty', 'difficulty_level'],
        'enemies': ['enemy', 'spawn_enemy', 'enemy_ai'],
        'shooting': ['shoot', 'fire', 'projectile', 'bullet'],
        'movement': ['move', 'velocity', 'position', 'speed'],
        'collision': ['collision', 'hit', 'collide', 'overlap'],
        'audio': ['sound', 'audio', 'play_sound', 'sfx'],
        'particles': ['particle', 'explosion', 'effect', 'vfx'],
    }
    
    # Scan all code files
    for file_path in project_dir.rglob('*'):
        if not file_path.is_file():
            continue
        if file_path.suffix not in ['.py', '.js', '.ts', '.gd', '.lua', '.cs']:
            continue
        
        try:
            content = file_path.read_text().lower()
            
            for feature, keywords in indicators.items():
                if any(kw in content for kw in keywords):
                    implemented.add(feature)
        except Exception:
            continue
    
    return list(implemented)


def validate_feature_coverage(user_spec: str, project_dir, platform: str) -> FeatureCoverage:
    """
    Compare requested features against implemented features.
    
    Returns coverage metrics and quality tier assessment.
    """
    requested = extract_requested_features(user_spec)
    implemented = detect_implemented_features(project_dir, platform)
    
    # Match requested features to implemented features (fuzzy matching)
    matched = []
    missing = []
    
    for req_feature in requested:
        req_lower = req_feature.lower()
        # Check if any implemented feature relates to this request
        found = False
        for impl_feature in implemented:
            # Simple keyword overlap check
            req_words = set(req_lower.split())
            impl_words = set(impl_feature.split())
            if req_words & impl_words:  # Any overlap
                matched.append(req_feature)
                found = True
                break
        if not found:
            missing.append(req_feature)
    
    coverage = len(matched) / len(requested) if requested else 1.0
    
    # Determine quality tier based on coverage
    if coverage >= 0.8:
        tier = "complete"
    elif coverage >= 0.5:
        tier = "acceptable"
    else:
        tier = "minimal"
    
    return FeatureCoverage(
        requested_features=requested,
        implemented_features=implemented,
        missing_features=missing,
        coverage_percent=coverage * 100,
        quality_tier=tier
    )
```

### Layer 2: Gameplay Loop Validation

**When**: After integration pass
**Purpose**: Verify core gameplay loop is actually playable

```python
"""
Gameplay Loop Validation
========================
Validates that the core gameplay loop is present and connected.

A playable game must have:
1. Input → Action pipeline
2. Action → Consequence pipeline  
3. Consequence → Feedback pipeline
4. Win/Lose conditions

This is the MINIMUM bar for "playable game" regardless of size.
"""

from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path


@dataclass
class GameplayLoopResult:
    has_input_handling: bool
    has_player_actions: bool
    has_consequences: bool  # collision, damage, scoring
    has_feedback: bool  # visual/audio response
    has_win_lose_condition: bool
    is_playable: bool
    missing_components: List[str]


def validate_gameplay_loop(project_dir: Path, platform: str) -> GameplayLoopResult:
    """
    Scan project to verify the core gameplay loop is complete.
    """
    # Component detection flags
    has_input = False
    has_action = False
    has_consequence = False
    has_feedback = False
    has_win_lose = False
    
    # Keywords indicating each component
    input_keywords = ['input', 'key', 'mouse', 'touch', 'button', 'pressed']
    action_keywords = ['move', 'shoot', 'fire', 'attack', 'jump', 'interact']
    consequence_keywords = ['damage', 'hit', 'collision', 'score', 'health', 'kill']
    feedback_keywords = ['particle', 'animation', 'sound', 'effect', 'shake', 'flash']
    win_lose_keywords = ['game_over', 'win', 'lose', 'victory', 'defeat', 'dead', 'lives']
    
    # Scan all code files
    for file_path in project_dir.rglob('*'):
        if not file_path.is_file():
            continue
        if file_path.suffix not in ['.py', '.js', '.ts', '.gd', '.lua', '.cs']:
            continue
        
        try:
            content = file_path.read_text().lower()
            
            if not has_input and any(kw in content for kw in input_keywords):
                has_input = True
            if not has_action and any(kw in content for kw in action_keywords):
                has_action = True
            if not has_consequence and any(kw in content for kw in consequence_keywords):
                has_consequence = True
            if not has_feedback and any(kw in content for kw in feedback_keywords):
                has_feedback = True
            if not has_win_lose and any(kw in content for kw in win_lose_keywords):
                has_win_lose = True
            
            # Early exit if we found everything
            if all([has_input, has_action, has_consequence, has_feedback, has_win_lose]):
                break
        except Exception:
            continue
    
    # Determine what's missing
    missing = []
    if not has_input:
        missing.append("Input handling (no keyboard/mouse/touch input detected)")
    if not has_action:
        missing.append("Player actions (no move/shoot/interact methods found)")
    if not has_consequence:
        missing.append("Game consequences (no collision/damage/scoring logic)")
    if not has_feedback:
        missing.append("Player feedback (no animations/particles/sounds)")
    if not has_win_lose:
        missing.append("Win/lose conditions (no game over or victory logic)")
    
    # Game is playable if it has at least: input, action, and some consequence
    # Feedback and win/lose are nice-to-have for minimal playability
    is_playable = has_input and has_action and has_consequence
    
    return GameplayLoopResult(
        has_input_handling=has_input,
        has_player_actions=has_action,
        has_consequences=has_consequence,
        has_feedback=has_feedback,
        has_win_lose_condition=has_win_lose,
        is_playable=is_playable,
        missing_components=missing
    )
```

### Layer 3: Quality-to-Scope Ratio

**When**: Final gate check before approval
**Purpose**: Ensure game quality matches build complexity

```python
"""
Quality-to-Scope Validation
===========================
Validates that game quality/polish matches the build size.

Small builds (1-3 units) can be minimal prototypes.
Large builds (7+ units) must be polished and feature-complete.
"""

from dataclasses import dataclass
from enum import Enum


class BuildSize(Enum):
    SMALL = "small"   # 1-3 units
    MEDIUM = "medium" # 4-6 units
    LARGE = "large"   # 7+ units


@dataclass
class QualityExpectations:
    min_feature_coverage: float  # percentage
    requires_progression: bool
    requires_content_variety: bool
    requires_polish: bool  # particles, juice, sound
    requires_balance: bool
    requires_tutorial: bool


# Quality expectations by build size
QUALITY_TIERS = {
    BuildSize.SMALL: QualityExpectations(
        min_feature_coverage=50.0,  # At least half of requested features
        requires_progression=False,
        requires_content_variety=False,
        requires_polish=False,
        requires_balance=False,
        requires_tutorial=False,
    ),
    BuildSize.MEDIUM: QualityExpectations(
        min_feature_coverage=70.0,
        requires_progression=True,
        requires_content_variety=True,
        requires_polish=True,
        requires_balance=False,  # Tuning optional for medium
        requires_tutorial=False,
    ),
    BuildSize.LARGE: QualityExpectations(
        min_feature_coverage=85.0,
        requires_progression=True,
        requires_content_variety=True,
        requires_polish=True,
        requires_balance=True,
        requires_tutorial=True,
    ),
}


def get_build_size(unit_count: int) -> BuildSize:
    """Classify build size by unit count."""
    if unit_count <= 3:
        return BuildSize.SMALL
    elif unit_count <= 6:
        return BuildSize.MEDIUM
    else:
        return BuildSize.LARGE


def validate_quality_to_scope(
    unit_count: int,
    feature_coverage: FeatureCoverage,
    gameplay_loop: GameplayLoopResult,
    project_dir: Path
) -> tuple[bool, List[str]]:
    """
    Validate that game quality meets expectations for its build size.
    
    Returns: (passes: bool, failures: List[str])
    """
    build_size = get_build_size(unit_count)
    expectations = QUALITY_TIERS[build_size]
    
    failures = []
    
    # Check feature coverage
    if feature_coverage.coverage_percent < expectations.min_feature_coverage:
        failures.append(
            f"Feature coverage {feature_coverage.coverage_percent:.0f}% below "
            f"minimum {expectations.min_feature_coverage:.0f}% for {build_size.value} build"
        )
    
    # Check gameplay loop (always required)
    if not gameplay_loop.is_playable:
        failures.append(f"Core gameplay loop incomplete: {', '.join(gameplay_loop.missing_components)}")
    
    # Check progression (if required)
    if expectations.requires_progression:
        has_progression = _detect_progression_system(project_dir)
        if not has_progression:
            failures.append(f"{build_size.value.title()} builds require progression system (levels/waves/unlocks)")
    
    # Check content variety (if required)
    if expectations.requires_content_variety:
        variety_score = _measure_content_variety(project_dir)
        if variety_score < 3:  # At least 3 distinct types (enemies, weapons, etc.)
            failures.append(
                f"{build_size.value.title()} builds require content variety "
                f"(found {variety_score} types, need 3+)"
            )
    
    # Check polish (if required)
    if expectations.requires_polish:
        has_polish = gameplay_loop.has_feedback  # Basic proxy for polish
        if not has_polish:
            failures.append(f"{build_size.value.title()} builds require polish (VFX/SFX/juice)")
    
    # Check balance (if required)
    if expectations.requires_balance:
        has_balance_unit = _has_balance_validator(project_dir)
        if not has_balance_unit:
            failures.append(f"{build_size.value.title()} builds require balance validation")
    
    # Check tutorial (if required)
    if expectations.requires_tutorial:
        has_tutorial = _detect_tutorial(project_dir)
        if not has_tutorial:
            failures.append(f"{build_size.value.title()} builds require tutorial/onboarding")
    
    passes = len(failures) == 0
    return passes, failures


def _detect_progression_system(project_dir: Path) -> bool:
    """Check if game has progression (levels, waves, upgrades, unlocks)."""
    progression_keywords = [
        'level', 'wave', 'stage', 'upgrade', 'unlock', 'progression',
        'experience', 'xp', 'levelup', 'advance'
    ]
    
    for file_path in project_dir.rglob('*.gd'):  # Adjust for platform
        try:
            content = file_path.read_text().lower()
            if any(kw in content for kw in progression_keywords):
                return True
        except Exception:
            continue
    
    return False


def _measure_content_variety(project_dir: Path) -> int:
    """
    Count distinct content types (enemies, weapons, power-ups, etc.).
    
    Returns number of distinct content categories found.
    """
    variety_indicators = {
        'enemies': ['enemy', 'monster', 'mob'],
        'weapons': ['weapon', 'gun', 'sword'],
        'powerups': ['powerup', 'pickup', 'boost'],
        'levels': ['level', 'stage', 'scene'],
        'abilities': ['ability', 'skill', 'power'],
    }
    
    found_categories = set()
    
    for file_path in project_dir.rglob('*'):
        if not file_path.is_file() or file_path.suffix not in ['.gd', '.py', '.js', '.ts']:
            continue
        
        try:
            content = file_path.read_text().lower()
            for category, keywords in variety_indicators.items():
                if any(kw in content for kw in keywords):
                    found_categories.add(category)
        except Exception:
            continue
    
    return len(found_categories)


def _has_balance_validator(project_dir: Path) -> bool:
    """Check if project has a balance validation unit."""
    balance_files = ['balance_validator', 'balance_check', 'game_balance']
    
    for file_path in project_dir.rglob('*'):
        if any(bf in file_path.name.lower() for bf in balance_files):
            return True
    
    return False


def _detect_tutorial(project_dir: Path) -> bool:
    """Check if game has tutorial/onboarding."""
    tutorial_keywords = ['tutorial', 'intro', 'onboard', 'help', 'instructions']
    
    for file_path in project_dir.rglob('*'):
        if not file_path.is_file():
            continue
        
        try:
            content = file_path.read_text().lower()
            if any(kw in content for kw in tutorial_keywords):
                return True
        except Exception:
            continue
    
    return False
```

## Integration into Conductor Pipeline

**Where to run these checks**:

```python
# In conductor/integrator.py, after integration completes

def finalize_integration(project_dir: Path, plan: ProjectPlan) -> IntegrationResult:
    """Run integration pass + quality validation."""
    
    # Existing integration logic...
    
    # NEW: Quality validation
    print("[conductor] 🎮 Running gameplay quality validation...")
    
    # Layer 1: Feature coverage
    feature_coverage = validate_feature_coverage(
        plan.original_spec,
        project_dir,
        plan.platform
    )
    print(f"  Feature coverage: {feature_coverage.coverage_percent:.0f}% ({feature_coverage.quality_tier})")
    if feature_coverage.missing_features:
        print(f"  Missing: {', '.join(feature_coverage.missing_features[:3])}")
    
    # Layer 2: Gameplay loop
    gameplay_loop = validate_gameplay_loop(project_dir, plan.platform)
    if gameplay_loop.is_playable:
        print(f"  ✅ Core gameplay loop complete")
    else:
        print(f"  ❌ Gameplay loop incomplete:")
        for component in gameplay_loop.missing_components:
            print(f"    - {component}")
    
    # Layer 3: Quality-to-scope ratio
    quality_check_passed, quality_failures = validate_quality_to_scope(
        len(plan.units),
        feature_coverage,
        gameplay_loop,
        project_dir
    )
    
    if quality_check_passed:
        print(f"  ✅ Quality meets expectations for {len(plan.units)}-unit build")
    else:
        print(f"  ❌ Quality below expectations:")
        for failure in quality_failures:
            print(f"    - {failure}")
    
    # Decide: fail build or soft-warn?
    if not gameplay_loop.is_playable:
        # Hard fail: no playable loop = not a game
        raise QualityValidationError("Core gameplay loop incomplete - game is not playable")
    
    if not quality_check_passed:
        # Soft fail: mark as "needs improvement" but don't block
        result.quality_warnings = quality_failures
        result.quality_tier = feature_coverage.quality_tier
    
    return result
```

## Quality Metrics Dashboard

Track these metrics over time to improve build quality:

```python
# Store in database after each build completes
quality_metrics = {
    "build_id": "8f1a5d76",
    "unit_count": 8,
    "build_size": "large",
    "feature_coverage_pct": 65.0,
    "has_playable_loop": False,
    "quality_tier": "minimal",
    "missing_features": ["power-ups", "progressive difficulty"],
    "missing_loop_components": ["Win/lose conditions"],
    "quality_failures": [
        "Feature coverage 65% below minimum 85% for large build",
        "Large builds require tutorial/onboarding"
    ],
    "passed_quality_check": False,
}
```

## Example: Build 8f1a5d76 Quality Report

If these checks had run on build 8f1a5d76:

```
🎮 Running gameplay quality validation...

  Feature coverage: 40% (minimal)
  Missing: power-ups, progressive difficulty, score tracking

  ❌ Gameplay loop incomplete:
    - Win/lose conditions (no game over or victory logic)
    - Player feedback (no animations/particles/sounds)

  ❌ Quality below expectations:
    - Feature coverage 40% below minimum 85% for large build
    - Core gameplay loop incomplete: Win/lose conditions, Player feedback
    - Large builds require progression system (levels/waves/unlocks)
    - Large builds require content variety (found 2 types, need 3+)
    - Large builds require polish (VFX/SFX/juice)
    - Large builds require tutorial/onboarding

❌ BUILD FAILED: Core gameplay loop incomplete - game is not playable
```

This would have **blocked the build from being approved** and provided actionable feedback.

## Summary

The original quality fix addressed **technical completeness** (syntax, files, platform).

This extension addresses **gameplay quality** (features, loop, polish) scaled to build size:

- **Small builds**: Must have playable loop + 50% features
- **Medium builds**: Must have loop + progression + 70% features + polish
- **Large builds**: Must have loop + progression + variety + balance + tutorial + 85% features

This ensures we don't approve technically-complete-but-unplayable games, and that quality scales with scope.
