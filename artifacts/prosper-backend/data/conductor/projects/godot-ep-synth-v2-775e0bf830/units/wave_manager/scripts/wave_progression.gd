extends RefCounted
class_name WaveProgression

# Handles wave progression logic and state management

signal wave_started(wave_number: int)
signal wave_completed(wave_number: int)
signal boss_triggered
signal wave_reset

var current_wave: int = 0
var state: int = wave_constants.WaveState.IDLE
var boss_cooldown_timer: float = 0.0
var wave_skip_timer: float = 0.0
var wave_configs: Array[WaveConfig] = []

func _init(configs: Array[WaveConfig] = []):
    wave_configs = configs.duplicate()
    _validate_configs()

func _validate_configs() -> bool:
    for config in wave_configs:
        if not config.validate():
            push_error("Invalid wave configuration for wave %d" % config.wave_number)
            return false
    return true

func start_wave(wave_number: int) -> bool:
    if state != wave_constants.WaveState.IDLE and state != wave_constants.WaveState.COMPLETED:
        return false

    if wave_number < 1 or wave_number > wave_configs.size():
        return false

    current_wave = wave_number
    state = wave_constants.WaveState.RUNNING
    wave_started.emit(current_wave)
    return true

func complete_wave() -> bool:
    if state != wave_constants.WaveState.RUNNING:
        return false

    state = wave_constants.WaveState.COMPLETED
    wave_completed.emit(current_wave)

    # Check if boss should trigger
    if current_wave >= wave_constants.WAVE_BOSS_TRIGGER:
        trigger_boss()

    return true

func trigger_boss() -> bool:
    if state != wave_constants.WaveState.COMPLETED:
        return false

    state = wave_constants.WaveState.BOSS
    boss_triggered.emit()
    boss_cooldown_timer = wave_constants.BOSS_COOLDOWN_SECONDS
    return true

func end_boss() -> bool:
    if state != wave_constants.WaveState.BOSS:
        return false

    state = wave_constants.WaveState.COOLDOWN
    return true

func cooldown_update(delta: float) -> bool:
    if state == wave_constants.WaveState.COOLDOWN:
        boss_cooldown_timer -= delta
        if boss_cooldown_timer <= 0:
            state = wave_constants.WaveState.IDLE
            return true
    elif state == wave_constants.WaveState.RUNNING:
        wave_skip_timer = max(0, wave_skip_timer - delta)

    return false

func reset_waves() -> void:
    current_wave = 0
    state = wave_constants.WaveState.IDLE
    boss_cooldown_timer = 0.0
    wave_skip_timer = 0.0
    wave_reset.emit()

func can_skip_wave() -> bool:
    return wave_skip_timer <= 0

func start_wave_skip_cooldown() -> void:
    wave_skip_timer = wave_constants.WAVE_SKIP_COOLDOWN

func get_current_wave_config() -> WaveConfig:
    if current_wave > 0 and current_wave <= wave_configs.size():
        return wave_configs[current_wave - 1]
    return null

func get_next_wave_number() -> int:
    return current_wave + 1