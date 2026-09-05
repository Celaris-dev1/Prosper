extends Node3D
class_name Game

const Player = preload("res://scripts/integration_pass/player.gd")
@onready var player: CharacterBody3D = $Player
@onready var obstacle_manager: ObstacleManager = $ObstacleManager
@onready var game_manager: GameManager = $GameManager

func _ready():
	obstacle_manager.obstacle_hit.connect(_on_obstacle_hit)
	obstacle_manager.orb_collected.connect(_on_orb_collected)
	game_manager.score_changed.connect(_on_score_changed)

func _physics_process(delta):
	var input_dir := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var direction := (transform.basis * Vector3(input_dir.x, 0, input_dir.y)).normalized()
	if direction:
		player.velocity.x = direction.x * player.speed
		player.velocity.z = direction.z * player.speed
	else:
		player.velocity.x = move_toward(player.velocity.x, 0, player.speed)
		player.velocity.z = move_toward(player.velocity.z, 0, player.speed)
	player.move_and_slide()

func _on_obstacle_hit():
	game_manager.game_over.emit()

func _on_orb_collected():
	game_manager.add_score(10)

func _on_score_changed(new_score: int):
	# UI updates handled by ui_manager (separate unit)
	pass