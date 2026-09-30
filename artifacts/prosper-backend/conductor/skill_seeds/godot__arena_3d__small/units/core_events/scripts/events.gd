extends Node
# The one shared bus. Units talk through these signals instead of reaching into each other.

signal start_requested
signal score_changed(score: int)
signal health_changed(health: int)
signal wave_changed(wave: int)
signal player_died(score: int, wave: int)
signal arena_cleared(score: int, wave: int)
signal shake_requested(amount: float)
signal online_requested
signal online_failed(message: String)
signal offline_requested

var score: int = 0
var wave: int = 0
var health: int = 100
var running: bool = false


func _ready() -> void:
	start_requested.connect(_on_start)
	player_died.connect(func(_s: int, _w: int) -> void: _finish())
	arena_cleared.connect(func(_s: int, _w: int) -> void: _finish())
	publish()


func _on_start() -> void:
	score = 0
	wave = 0
	health = 100
	running = true
	publish()


func _finish() -> void:
	running = false
	publish()


func add_score(n: int) -> void:
	score += n
	score_changed.emit(score)
	publish()


func set_health(h: int) -> void:
	health = h
	health_changed.emit(h)
	publish()


func set_wave(w: int) -> void:
	wave = w
	wave_changed.emit(w)
	publish()


# The play gate reads this through the pipeline's ProsperProbe autoload.
func publish() -> void:
	get_tree().root.set_meta("prosper_state", {"running": running, "score": score, "wave": wave, "health": health})
