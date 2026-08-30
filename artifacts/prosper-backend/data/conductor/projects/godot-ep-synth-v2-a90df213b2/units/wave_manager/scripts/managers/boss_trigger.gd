class_name BossTrigger
extends Node

## Manages boss spawn conditions and failure handling.

signal boss_spawn_requested(boss_id: String)
signal boss_spawn_failed(boss_id: String, reason: String)
signal boss_defeated(boss_id: String)
signal boss_skipped(boss_id: String)

@export var required_wave_index: int = 5
@export var cooldown_after_failure: float = 30.0

var _current_wave: int = 0
var _can_trigger: bool = true
var _failure_timer: SceneTreeTimer

func _ready():
    _failure_timer = create_timer(cooldown_after_failure, false)
    _failure_timer.timeout.connect(_on_cooldown_end)

func update_wave(wave_index: int) -> void:
    _current_wave = wave_index
    _can_trigger = true

func try_trigger(boss_id: String) -> bool:
    if not _can_trigger:
        boss_spawn_failed.emit(boss_id, "Cooldown active")
        return false
    if _current_wave < required_wave_index:
        boss_spawn_failed.emit(boss_id, "Wave requirement not met")
        return false

    _can_trigger = false
    boss_spawn_requested.emit(boss_id)
    return true

func handle_spawn_failure(boss_id: String, reason: String) -> void:
    boss_spawn_failed.emit(boss_id, reason)
    _failure_timer.start(cooldown_after_failure)

func handle_spawn_success(boss_id: String) -> void:
    _can_trigger = false

func handle_defeat(boss_id: String) -> void:
    boss_defeated.emit(boss_id)
    _can_trigger = true

func skip_boss(boss_id: String) -> void:
    boss_skipped.emit(boss_id)
    _can_trigger = true

func _on_cooldown_end() -> void:
    _can_trigger = true

func cleanup() -> void:
    if _failure_timer:
        _failure_timer.stop()
        _failure_timer.queue_free()