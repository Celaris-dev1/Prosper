class_name WaveConfig
extends RefCounted

## Wave configuration data class. Validates difficulty progression.

@export var enemy_types: Array[String] = []
@export var spawn_counts: Array[int] = []
@export var spawn_interval: float = 1.0
@export var wave_duration: float = 10.0
@export var difficulty_multiplier: float = 1.0
@export var is_boss_wave: bool = false
@export var boss_id: String = ""

func _init(
    p_enemy_types: Array[String],
    p_spawn_counts: Array[int],
    p_spawn_interval: float,
    p_wave_duration: float,
    p_difficulty_multiplier: float,
    p_is_boss_wave: bool = false,
    p_boss_id: String = ""
):
    enemy_types = p_enemy_types
    spawn_counts = p_spawn_counts
    spawn_interval = p_spawn_interval
    wave_duration = p_wave_duration
    difficulty_multiplier = p_difficulty_multiplier
    is_boss_wave = p_is_boss_wave
    boss_id = p_boss_id
    validate()

func validate() -> bool:
    if enemy_types.size() == 0:
        push_error("WaveConfig: enemy_types cannot be empty")
        return false
    if spawn_counts.size() == 0:
        push_error("WaveConfig: spawn_counts cannot be empty")
        return false
    if enemy_types.size() != spawn_counts.size():
        push_error("WaveConfig: enemy_types and spawn_counts must have same length")
        return false
    if spawn_interval <= 0:
        push_error("WaveConfig: spawn_interval must be positive")
        return false
    if wave_duration <= 0:
        push_error("WaveConfig: wave_duration must be positive")
        return false
    if difficulty_multiplier <= 0:
        push_error("WaveConfig: difficulty_multiplier must be positive")
        return false
    if is_boss_wave and boss_id.is_empty():
        push_error("WaveConfig: boss_id required for boss waves")
        return false
    return true

func to_dict() -> Dictionary:
    return {
        "enemy_types": enemy_types,
        "spawn_counts": spawn_counts,
        "spawn_interval": spawn_interval,
        "wave_duration": wave_duration,
        "difficulty_multiplier": difficulty_multiplier,
        "is_boss_wave": is_boss_wave,
        "boss_id": boss_id
    }

func from_dict(data: Dictionary) -> WaveConfig:
    return WaveConfig.new(
        data.get("enemy_types", []),
        data.get("spawn_counts", []),
        data.get("spawn_interval", 1.0),
        data.get("wave_duration", 10.0),
        data.get("difficulty_multiplier", 1.0),
        data.get("is_boss_wave", false),
        data.get("boss_id", "")
    )