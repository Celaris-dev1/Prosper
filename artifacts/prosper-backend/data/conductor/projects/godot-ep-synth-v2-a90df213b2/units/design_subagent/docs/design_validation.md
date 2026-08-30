# Design Validation System

## Overview
The Design Subagent validates all game systems against the Game Design Document (GDD) to ensure consistency in mechanics, balance, and asset references. It flags deviations in:
- Wave difficulty curves
- Scoring systems
- HUD layout and visibility
- Asset references (missing/incorrect)
- Conflicting design rules

## Components

### 1. Rules Engine (`rules.gd`)
- **Purpose**: Defines all design rules from the GDD as programmatically checkable conditions.
- **Key Features**:
  - Wave difficulty validation (enemy count, health, spawn rate)
  - Scoring formula verification
  - HUD element positioning and visibility checks
  - Asset reference existence validation

### 2. Validator (`validator.gd`)
- **Purpose**: Core validation logic that applies rules to game state/data.
- **Key Features**:
  - Rule application pipeline
  - Severity-based issue categorization (ERROR, WARNING, INFO)
  - Context-aware validation (e.g., wave number affects difficulty checks)

### 3. Reporter (`reporter.gd`)
- **Purpose**: Formats and outputs validation results.
- **Key Features**:
  - Console output with color coding
  - Structured JSON output for CI integration
  - Summary statistics (total issues, by severity)

### 4. Test Suite (`design_test.gd`)
- **Purpose**: Unit tests for all validation components.
- **Coverage**:
  - Rule condition edge cases
  - Validator integration
  - Reporter output formats
  - Performance with large rule sets

## Validation Rules

### Wave Difficulty
| Wave | Max Enemies | Enemy Health Multiplier | Spawn Rate (sec) |
|------|-------------|-------------------------|------------------|
| 1-5  | 5           | 1.0                     | 2.0              |
| 6-10 | 8           | 1.2                     | 1.5              |
| 11-15| 12          | 1.5                     | 1.0              |
| 16-20| 15          | 1.8                     | 0.8              |

### Scoring
- Base enemy kill: 100 points
- Multiplier: 1 + (wave_number * 0.1)
- Boss kill: 1000 + (wave_number * 100)
- Pickup collection: 50 points

### HUD Requirements
- Player health: Always visible, top-left
- Score: Always visible, top-right
- Wave info: Visible during waves, center-top
- Mini-map: Bottom-right, 150x150px
- Ability cooldowns: Bottom-center

## Usage

### In-Editor Validation
```gdscript
var validator = DesignValidator.new()
validator.add_rules_from_gdd()
var issues = validator.validate_game_state(game_state)
DesignReporter.print_issues(issues)
```

### CI Integration
```bash
godot --path /path/to/project -s design_test.gd
```

## Edge Cases Handled
1. **Conflicting Rules**: Last-defined rule takes precedence (with warning)
2. **Missing Assets**: Reported as ERROR with asset path
3. **Invalid Wave Numbers**: Clamped to nearest valid range
4. **HUD Overlaps**: Detected via rectangle intersection checks