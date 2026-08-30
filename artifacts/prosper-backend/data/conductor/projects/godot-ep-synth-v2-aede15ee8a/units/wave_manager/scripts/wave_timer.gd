extends Node
class_name WaveTimer

signal wave_delay_finished
signal spawn_interval_finished

var _wave_delay: float = 0.0
var _spawn_interval: float = 0.0
var _time_remaining: float = 0.0
var _is_active: bool = false

func start_wave_delay(delay: float) -> void:
	_wave_delay = delay
	_time_remaining = delay
	_is_active = true
	set_process(true)

func start_spawn_interval(interval: float) -> void:
	_spawn_interval = interval
	_time_remaining = interval
	_is_active = true
	set_process(true)

func stop() -> void:
	_is_active = false
	set_process(false)

func _process(delta: float) -> void:
	if not _is_active:
		return

	_time_remaining -= delta
	if _time_remaining <= 0.0:
		_is_active = false
		set_process(false)
		if _wave_delay > 0.0:
			emit_signal("wave_delay_finished")
		else:
			emit_signal("spawn_interval_finished")