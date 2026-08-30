extends RefCounted
class_name WaveConfig

# Wave configuration data structure
# Used to define enemy spawn patterns for each wave

@export var wave_number: int
@export var duration: float = wave_constants.DEFAULT_WAVE_DURATION
@export var spawn_interval: float = wave_constants.DEFAULT_SPAWN_INTERVAL
@export var spawn_mode: int = wave_constants.SpawnMode.SEQUENTIAL
@export var enemy_types: Array[String] = []
@export var enemy_counts: Array[int] = []
@export var enemy_speed_multipliers: Array[float] = []
@export var total_enemies: int = 0

func _init(
    p_wave_number: int,
    p_duration: float = wave_constants.DEFAULT_WAVE_DURATION,
    p_spawn_interval: float = wave_constants.DEFAULT_SPAWN_INTERVAL,
    p_spawn_mode: int = wave_constants.SpawnMode.SEQUENTIAL,
    p_enemy_types: Array[String] = [],
    p_enemy_counts: Array[int] = [],
    p_enemy_speed_multipliers: Array[float] = []
):
    wave_number = p_wave_number
    duration = p_duration
    spawn_interval = p_spawn_interval
    spawn_mode = p_spawn_mode
    enemy_types = p_enemy_types.duplicate()
    enemy_counts = p_enemy_counts.duplicate()
    enemy_speed_multipliers = p_enemy_speed_multipliers.duplicate()
    _calculate_total_enemies()

func _calculate_total_enemies():
    total_enemies = 0
    for count in enemy_counts:
        total_enemies += count

func validate() -> bool:
    # Check wave number is positive
    if wave_number <= 0:
        return false

    # Check duration is positive
    if duration <= 0:
        return false

    # Check spawn interval is positive
    if spawn_interval <= 0:
        return false

    # Check enemy types and counts match
    if enemy_types.size() != enemy_counts.size():
        return false

    # Check all enemy types are valid
    for enemy_type in enemy_types:
        if not wave_constants.VALID_ENEMY_TYPES.has(enemy_type):
            return false

    # Check all counts are positive
    for count in enemy_counts:
        if count <= 0:
            return false

    # Check speed multipliers size matches (optional)
    if enemy_speed_multipliers.size() > 0 and enemy_speed_multipliers.size() != enemy_types.size():
        return false

    return true

func get_enemy_config(index: int) -> Dictionary:
    if index < 0 or index >= enemy_types.size():
        return {}
    return {
        "type": enemy_types[index],
        "count": enemy_counts[index],
        "speed_multiplier": enemy_speed_multipliers[index] if enemy_speed_multipliers.size() > index else wave_constants.DEFAULT_ENEMY_SPEED_MULTIPLIER
    }