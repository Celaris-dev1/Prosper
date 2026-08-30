extends Node

signal timer_completed
signal timer_paused
signal timer_resumed

@onready var _timer: Timer = Timer.new()
var _remaining_time: float = 0.0
var _is_paused: bool = false

func _ready():
	add_child(_timer)
	_timer.timeout.connect(_on_timeout)
	_timer.wait_time = 0.0

func start_timer(duration: float):
	_remaining_time = duration
	_timer.wait_time = duration
	_timer.start()
	_is_paused = false

func pause_timer():
	if _timer.is_stopped():
		return
	_remaining_time = _timer.time_left
	_timer.pause()
	_is_paused = true
	timer_paused.emit()

func resume_timer():
	if not _is_paused:
		return
	_timer.wait_time = _remaining_time
	_timer.start()
	_is_paused = false
	timer_resumed.emit()

func stop_timer():
	_timer.stop()
	_remaining_time = 0.0
	_is_paused = false

func _on_timeout():
	timer_completed.emit()

func get_time_left() -> float:
	if _is_paused:
		return _remaining_time
	return _timer.time_left