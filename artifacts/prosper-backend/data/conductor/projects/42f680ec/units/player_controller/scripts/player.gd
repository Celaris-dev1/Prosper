extends CharacterBody2D

## Player.gd - Main player controller script.
## Handles movement, interactions, and state management.

class_name Player

@export var input_handler: PlayerInput
@export var collision_handler: PlayerCollision

@onready var sprite: Sprite2D = $Sprite2D
@onready var animation_player: AnimationPlayer = $AnimationPlayer

var is_repairing: bool = false
var is_shooting: bool = false
var current_health: int = 100
var max_health: int = 100

func _ready() -> void:
	if input_handler:
		input_handler.move_input_changed.connect(_on_move_input_changed)
		input_handler.shoot_pressed.connect(_on_shoot_pressed)
		input_handler.repair_pressed.connect(_on_repair_pressed)
	if collision_handler:
		collision_handler.collision_started.connect(_on_collision_started)
		collision_handler.collision_ended.connect(_on_collision_ended)
		collision_handler.out_of_bounds.connect(_on_out_of_bounds)

func _physics_process(delta: float) -> void:
	if input_handler:
		var direction: Vector2 = input_handler._input_buffer
		if direction != Vector2.ZERO:
			velocity = direction * input_handler.move_speed
			# Update sprite rotation to face movement direction
			sprite.rotation = direction.angle()
			move_and_slide()
		else:
			velocity = Vector2.ZERO
			move_and_slide()

func _on_move_input_changed(direction: Vector2) -> void:
	if direction.length() > 0:
		animation_player.play("walk")
	else:
		animation_player.play("idle")

func _on_shoot_pressed() -> void:
	if not is_shooting:
		is_shooting = true
		animation_player.play("shoot")
		# Emit shoot event or spawn projectile here
		# Example: spawn_projectile()
		await animation_player.current_animation_finished
		is_shooting = false

func _on_repair_pressed() -> void:
	if not is_repairing:
		is_repairing = true
		animation_player.play("repair")
		# Emit repair event here
		await animation_player.current_animation_finished
		is_repairing = false

func _on_collision_started(body: Node2D) -> void:
	pass # Handle collision (e.g., with enemies or walls)

func _on_collision_ended(body: Node2D) -> void:
	pass # Handle collision end

func _on_out_of_bounds() -> void:
	# Clamp position to bounds (handled in collision_handler)
	pass

func take_damage(amount: int) -> void:
	current_health = max(0, current_health - amount)
	if current_health <= 0:
		die()

func die() -> void:
	queue_free()