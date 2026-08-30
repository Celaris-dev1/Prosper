extends CharacterBody2D

const EnemyAI = preload("res://scripts/enemy_system/enemy_ai.gd")
signal health_changed(new_health: int, max_health: int)
signal died
signal shoot(projectile_scene: PackedScene, direction: Vector2, shoot_position: Vector2)

@export var max_health: int = 100
@export var speed: float = 100.0
@export var damage: int = 10
@export var score_value: int = 50
@export var projectile_scene: PackedScene
@export var shoot_cooldown: float = 1.0
@export var collision_shape: CollisionShape2D

var health: int
var can_shoot: bool = true
var shoot_timer: float = 0.0
var direction: Vector2 = Vector2.ZERO
var ai_controller: EnemyAI

func _ready():
	health = max_health
	ai_controller = EnemyAI.new(self)
	ai_controller.initialize()
	$CollisionShape2D.set_deferred("shape", collision_shape.shape) if collision_shape else null

func _physics_process(delta: float):
	ai_controller.update(delta)
	_move(delta)
	_shoot_update(delta)

func _move(delta: float):
	direction = ai_controller.get_direction()
	velocity = direction * speed
	move_and_slide()

func _shoot_update(delta: float):
	if can_shoot:
		return
	shoot_timer += delta
	if shoot_timer >= shoot_cooldown:
		can_shoot = true
		shoot_timer = 0.0

func take_damage(amount: int):
	health = max(0, health - amount)
	health_changed.emit(health, max_health)
	if health <= 0:
		die()

func die():
	died.emit()
	queue_free()

func shoot_at_target(target_position: Vector2):
	if not can_shoot or not projectile_scene:
		return
	var shoot_dir = (target_position - global_position).normalized()
	var shoot_pos = global_position + shoot_dir * 20.0
	shoot.emit(projectile_scene, shoot_dir, shoot_pos)
	can_shoot = false
	shoot_timer = 0.0

func get_health_percentage() -> float:
	return float(health) / max_health if max_health > 0 else 0.0