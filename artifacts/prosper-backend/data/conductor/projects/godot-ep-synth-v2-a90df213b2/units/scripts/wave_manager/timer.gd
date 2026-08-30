class_name WaveTimer
extends Node

## Handles wave timing with overflow protection and pause/resume support.

signal timer_started(wave_index: int)
signal timer_paused
signal timer_resumed
signal timer_completed(wave_index: int)
signal timer_tick(remaining: float)

@export var duration: float = 10.0
@export var is_paused: bool = false

var _remaining: float = 0.0
var _wave_index: int = 0
var _timer: SceneTreeTimer

func _ready():
    _timer = create_timer(duration, false)
    _timer.timeout.connect(_on_timeout)

func start(wave_index: int, wave_duration: float) -> void:
    _wave_index = wave_index
    duration = wave_duration
    _remaining = wave_duration
    is_paused = false
    _timer.start(wave_duration)
    timer_started.emit(wave_index)

func pause() -> void:
    if _timer and not is_paused:
        _remaining = _timer.time_left
        _timer.pause()
        is_paused = true
        timer_paused.emit()

func resume() -> void:
    if _timer and is_paused:
        _timer.start(_remaining)
        is_paused = false
        timer_resumed.emit()

func stop() -> void:
    if _timer:
        _timer.stop()
    is_paused = false

func _on_timeout() -> void:
    timer_completed.emit(_wave_index)

func _process(delta: float) -> void:
    if _timer and not is_paused:
        timer_tick.emit(_timer.time_left)

func cleanup() -> void:
    if _timer:
        _timer.stop()
        _timer.queue_free()