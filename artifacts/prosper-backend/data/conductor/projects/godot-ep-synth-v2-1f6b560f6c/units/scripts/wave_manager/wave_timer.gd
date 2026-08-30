extends Node

## Handles all timing-related functionality for the wave system.
## Emits signals for wave start, end, and cooldown periods.

signal wave_started(wave_number: int)
signal wave_ended(wave_number: int)
signal cooldown_started(wave_number: int)
signal cooldown_ended(wave_number: int)
signal boss_intro_started
signal boss_intro_ended

@export var config: WaveConfig
var _current_wave := 0
var _timer: Timer
var _is_paused := false

func _ready():
	_timer = Timer.new()
	_timer.timeout.connect(_on_timer_timeout)
	add_child(_timer)

func start_wave_timer(wave_number: int):
	_current_wave = wave_number
	_is_paused = false

	if config.is_boss_wave(wave_number):
		_start_boss_intro()
	else:
		_start_wave()

func _start_boss_intro():
	boss_intro_started.emit()
	_timer.start(config.BOSS_INTRO_TIME)

func _start_wave():
	wave_started.emit(_current_wave)
	# Wave duration is determined by spawner, we just handle the cooldown after
	# The actual wave end will be triggered externally

func end_wave():
	wave_ended.emit(_current_wave)
	_start_cooldown()

func _start_cooldown():
	cooldown_started.emit(_current_wave)
	_timer.start(config.WAVE_COOLDOWN_TIME)

func _on_timer_timeout():
	if config.is_boss_wave(_current_wave):
		boss_intro_ended.emit()
	else:
		cooldown_ended.emit(_current_wave)

func pause_timer():
	_is_paused = true
	_timer.pause()

func resume_timer():
	_is_paused = false
	_timer.resume()

func is_paused() -> bool:
	return _is_paused