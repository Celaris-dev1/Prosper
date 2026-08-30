import math
from typing import List, Dict, Optional, Tuple
from dataclasses import asdict
from design_subagent.models import (
    DesignGoals,
    BalanceConfig,
    AssetAuditResult,
    LevelDesign,
    AssetType,
    EnemyType,
    DifficultyCurve,
)

class BalanceValidator:
    @staticmethod
    def validate_balance(
        config: BalanceConfig,
        goals: DesignGoals,
    ) -> Dict:
        violations = []
        warnings = []

        # Check player vs enemy balance
        for enemy_type, health in config.enemy_healths.items():
            damage = config.enemy_damages[enemy_type]
            player_dps = config.player_damage
            time_to_kill = health / player_dps
            if time_to_kill > 10:
                violations.append(
                    f"Player takes {time_to_kill:.1f}s to kill {enemy_type.value} (too long)"
                )
            elif time_to_kill > 5:
                warnings.append(
                    f"Player takes {time_to_kill:.1f}s to kill {enemy_type.value} (consider reducing)"
                )

        # Check difficulty curve alignment
        if goals.difficulty_curve == DifficultyCurve.LINEAR:
            expected_health_ratio = 1.0
        elif goals.difficulty_curve == DifficultyCurve.EXPONENTIAL:
            expected_health_ratio = 2.0
        elif goals.difficulty_curve == DifficultyCurve.LOGARITHMIC:
            expected_health_ratio = 0.5
        else:  # STEP
            expected_health_ratio = 1.5

        boss_health = config.enemy_healths[EnemyType.BOSS]
        melee_health = config.enemy_healths[EnemyType.MELEE]
        actual_ratio = boss_health / melee_health
        if abs(actual_ratio - expected_health_ratio) > 0.5:
            warnings.append(
                f"Boss health ratio ({actual_ratio:.1f}) deviates from expected "
                f"({expected_health_ratio:.1f}) for {goals.difficulty_curve.value} curve"
            )

        return {
            "is_valid": len(violations) == 0,
            "violations": violations,
            "warnings": warnings,
            "config": asdict(config),
        }

    @staticmethod
    def suggest_balance(
        goals: DesignGoals,
        current_config: Optional[BalanceConfig] = None,
    ) -> BalanceConfig:
        config = current_config or BalanceConfig()
        if goals.difficulty_curve == DifficultyCurve.EXPONENTIAL:
            config.difficulty_scaling_factor = 1.5
            config.enemy_healths[EnemyType.BOSS] = 500
        elif goals.difficulty_curve == DifficultyCurve.LOGARITHMIC:
            config.difficulty_scaling_factor = 0.8
            config.enemy_healths[EnemyType.BOSS] = 200
        else:
            config.difficulty_scaling_factor = 1.0
            config.enemy_healths[EnemyType.BOSS] = 300
        return config

class AssetAuditor:
    @staticmethod
    def audit_assets(
        asset_paths: List[str],
        goals: DesignGoals,
    ) -> AssetAuditResult:
        assets_by_type: Dict[AssetType, int] = {t: 0 for t in AssetType}
        unused_assets: List[str] = []
        duplicate_assets: List[str] = []
        oversized_assets: List[Tuple[str, int]] = []
        violations: List[str] = []
        total_assets = len(asset_paths)

        # Simulate type detection and checks
        for path in asset_paths:
            # In real implementation, this would inspect file metadata
            asset_type = AssetAuditor._infer_asset_type(path)
            assets_by_type[asset_type] += 1

            # Check for duplicates (simplified)
            if asset_paths.count(path) > 1 and path not in duplicate_assets:
                duplicate_assets.append(path)

            # Check for oversized assets (simulated)
            size_kb = hash(path) % 10000  # Mock size
            if size_kb > 5000:  # 5MB threshold
                oversized_assets.append((path, size_kb))

            # Check if asset type is allowed
            if asset_type not in goals.allowed_asset_types:
                violations.append(f"Disallowed asset type: {asset_type.value} ({path})")

        # Check total asset count
        if total_assets > goals.max_asset_count:
            violations.append(
                f"Asset count ({total_assets}) exceeds maximum ({goals.max_asset_count})"
            )

        # Check for unused assets (simulated - in real impl, would check project references)
        if len(asset_paths) > 0:
            unused_assets = asset_paths[:max(1, len(asset_paths) // 10)]  # Mock 10% unused

        is_compliant = len(violations) == 0

        return AssetAuditResult(
            total_assets=total_assets,
            assets_by_type=assets_by_type,
            unused_assets=unused_assets,
            duplicate_assets=duplicate_assets,
            oversized_assets=oversized_assets,
            is_compliant=is_compliant,
            violations=violations,
        )

    @staticmethod
    def _infer_asset_type(path: str) -> AssetType:
        path_lower = path.lower()
        if any(ext in path_lower for ext in [".png", ".jpg", ".svg", ".tres"]):
            return AssetType.SPRITE
        elif any(ext in path_lower for ext in [".wav", ".mp3", ".ogg"]):
            if "music" in path_lower:
                return AssetType.MUSIC
            return AssetType.SOUND
        elif any(ext in path_lower for ext in [".ttf", ".otf"]):
            return AssetType.FONT
        elif any(ext in path_lower for ext in [".tscn", ".scn"]):
            return AssetType.SCENE
        elif any(ext in path_lower for ext in [".gd", ".py"]):
            return AssetType.SCRIPT
        elif any(ext in path_lower for ext in [".tres", ".material"]):
            return AssetType.MATERIAL
        return AssetType.SPRITE

class LevelGenerator:
    @staticmethod
    def generate_level(
        width: int,
        height: int,
        goals: DesignGoals,
        balance_config: BalanceConfig,
    ) -> LevelDesign:
        # Basic room generation
        room_width = max(10, width // 4)
        room_height = max(10, height // 4)
        rooms = []

        for i in range(4):
            for j in range(4):
                x = i * room_width
                y = j * room_height
                if x + room_width <= width and y + room_height <= height:
                    rooms.append({
                        "x": x,
                        "y": y,
                        "width": room_width,
                        "height": room_height,
                        "type": "normal" if (i + j) % 3 != 0 else "treasure",
                    })

        # Place player and gate
        player_spawn = (room_width // 2, room_height // 2)
        gate_position = (width - room_width // 2, height - room_height // 2)

        # Place enemies
        enemy_placements = []
        enemy_types = list(EnemyType)
        for room in rooms:
            if room["type"] == "normal":
                for _ in range(2):  # 2 enemies per normal room
                    enemy_type = enemy_types[hash(room["x"] + room["y"]) % len(enemy_types)]
                    if enemy_type == EnemyType.BOSS and len([e for e in enemy_placements if e[2] == EnemyType.BOSS]) > 0:
                        enemy_type = EnemyType.MELEE  # Only one boss
                    x = room["x"] + hash(room["x"]) % (room["width"] - 4) + 2
                    y = room["y"] + hash(room["y"]) % (room["height"] - 4) + 2
                    enemy_placements.append((x, y, enemy_type))

        # Calculate difficulty score (simplified)
        total_enemies = len(enemy_placements)
        boss_count = len([e for e in enemy_placements if e[2] == EnemyType.BOSS])
        difficulty_score = (
            total_enemies * 0.1 +
            boss_count * 2.0 +
            balance_config.difficulty_scaling_factor * 10
        )

        # Estimate playtime (very rough)
        estimated_playtime_seconds = (
            (total_enemies * 15) +  # 15 seconds per enemy
            (len(rooms) * 5) +      # 5 seconds per room
            (width * height / 100)  # Area factor
        )

        return LevelDesign(
            width=width,
            height=height,
            rooms=rooms,
            enemy_placements=enemy_placements,
            player_spawn=player_spawn,
            gate_position=gate_position,
            difficulty_score=difficulty_score,
            estimated_playtime_seconds=estimated_playtime_seconds,
        )

    @staticmethod
    def validate_level(
        level: LevelDesign,
        goals: DesignGoals,
    ) -> Dict:
        violations = []
        warnings = []

        # Check playtime
        if level.estimated_playtime_seconds / 60 > goals.target_playtime_minutes * 1.2:
            violations.append(
                f"Estimated playtime ({level.estimated_playtime_seconds/60:.1f} min) "
                f"exceeds target ({goals.target_playtime_minutes} min) by >20%"
            )
        elif level.estimated_playtime_seconds / 60 < goals.target_playtime_minutes * 0.8:
            warnings.append(
                f"Estimated playtime ({level.estimated_playtime_seconds/60:.1f} min) "
                f"is below 80% of target ({goals.target_playtime_minutes} min)"
            )

        # Check enemy variety
        enemy_types_used = set(e[2] for e in level.enemy_placements)
        if len(enemy_types_used) < goals.enemy_variety_target * 0.7:
            warnings.append(
                f"Only {len(enemy_types_used)} enemy types used (target: {goals.enemy_variety_target})"
            )

        return {
            "is_valid": len(violations) == 0,
            "violations": violations,
            "warnings": warnings,
        }