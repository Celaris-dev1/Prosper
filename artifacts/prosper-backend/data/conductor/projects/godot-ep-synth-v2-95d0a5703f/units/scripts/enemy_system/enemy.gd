extends CharacterBody2D

# Enemy base class handling movement, health, and basic behavior

const EnemyAI = preload("res://scripts/enemy_system/enemy_ai.gd")
const EnemyConstants = preload("res://scripts/enemy_system/enemy_constants.gd")
signal health_changed(new_health: int, max_health: int)
signal died(score_value: int)
signal hit(player_damage: int)

@export var enemy_type: EnemyConstants.EnemyType = EnemyConstants.EnemyType.BASIC
@export var speed: float = EnemyConstants.SPEED_BASIC
@export var max_health: int = EnemyConstants.HEALTH_BASIC
@export var damage: int = EnemyConstants.DAMAGE_BASIC
@export var score_value: int = EnemyConstants.SCORE_BASIC

var health: int
var is_active: bool = true
var screen_bounds: Rect2
var player_ref: Node2D
var ai_controller: EnemyAI

@onready var collision_shape: CollisionShape2D = $CollisionShape2D
@onready var sprite: Sprite2D = $Sprite2D

func _ready() -> void:
	health = max_health
	_setup_from_type()
	ai_controller = EnemyAI.new(self)
	ai_controller.setup()
	_update_screen_bounds()
	get_tree().root.size_changed.connect(_update_screen_bounds)

func _setup_from_type() -> void:
	match enemy_type:
		EnemyConstants.EnemyType.BASIC:
			speed = EnemyConstants.SPEED_BASIC
			max_health = EnemyConstants.HEALTH_BASIC
			damage = EnemyConstants.DAMAGE_BASIC
			score_value = EnemyConstants.SCORE_BASIC
		EnemyConstants.EnemyType.FAST:
			speed = EnemyConstants.SPEED_FAST
			max_health = EnemyConstants.HEALTH_FAST
			damage = EnemyConstants.DAMAGE_FAST
			score_value = EnemyConstants.SCORE_FAST
		EnemyConstants.EnemyType.TANK:
			speed = EnemyConstants.SPEED_TANK
			max_health = EnemyConstants.HEALTH_TANK
			damage = EnemyConstants.DAMAGE_TANK
			score_value = EnemyConstants.SCORE_TANK
		EnemyConstants.EnemyType.BOSS:
			speed = EnemyConstants.SPEED_BOSS
			max_health = EnemyConstants.HEALTH_BOSS
			damage = EnemyConstants.DAMAGE_BOSS
			score_value = EnemyConstants.SCORE_BOSS
	health = max_health

func _update_screen_bounds() -> void:
	var root := get_tree().root
	screen_bounds = Rect2(Vector2.ZERO, root.size)

func _physics_process(delta: float) -> void:
	if not is_active:
		return

	ai_controller.update(delta)
	velocity = ai_controller.get_velocity() * speed
	move_and_slide()
	_clamp_to_screen()

func _clamp_to_screen() -> void:
	var clamped_position := position
	clamped_position.x = clamp(clamped_position.x, screen_bounds.position.x + EnemyConstants.SCREEN_PADDING, screen_bounds.end.x - EnemyConstants.SCREEN_PADDING)
	clamped_position.y = clamp(clamped_position.y, screen_bounds.position.y + EnemyConstants.SCREEN_PADDING, screen_bounds.end.y - EnemyConstants.SCREEN_PADDING)
	position = clamped_position

func take_damage(amount: int) -> void:
	if not is_active:
		return

	health -= amount
	health = max(health, 0)
	health_changed.emit(health, max_health)

	if health <= 0:
		die()

func die() -> void:
	is_active = false
	queue_free()
	died.emit(score_value)

func set_player_reference(player: Node2D) -> void:
	player_ref = player
	ai_controller.set_player_reference(player)

func get_position() -> Vector2:
	return position

func get_health_percentage() -> float:
	return float(health) / max_health if max_health > 0 else 0.0