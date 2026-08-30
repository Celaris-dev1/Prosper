extends Node
## ScoreManager - Centralized score tracking for collectibles
## Exported so coin.gd can access via get_node("/root/ScoreManager")

var score: int = 0
var high_score: int = 0

@onready var collect_particles: PackedScene = preload("res://assets/particles/collect_effect.tres")

func _ready():
	# Ensure this node persists across scene changes
	process_mode = Node.PROCESS_MODE_ALWAYS

func add_score(points: int) -> void:
	score += points
	if score > high_score:
		high_score = score
	# Emit signal for UI updates (connected by level_system)
	score_changed.emit(score)

func reset_score() -> void:
	score = 0

func spawn_collect_effect(position: Vector2) -> void:
	var particles = collect_particles.instantiate()
	if particles:
		particles.global_position = position
		get_tree().current_scene.add_child(particles)
		particles.play()
		# Auto-queue free after effect finishes
		particles.connect("finished", Callable(particles, "queue_free"))

signal score_changed(new_score: int)