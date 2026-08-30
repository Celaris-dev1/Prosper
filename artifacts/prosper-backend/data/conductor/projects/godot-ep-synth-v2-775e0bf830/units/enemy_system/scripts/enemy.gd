extends CharacterBody2D
class_name Enemy

# Enemy base class with health, damage, and core behavior
signal health_changed(new_health: int, max_health: int)
signal died(score_value: int)
signal hit(player_projectile: Node2D)

@export var enemy_type: EnemyConstants.EnemyType = EnemyConstants.EnemyType.BASIC
@export var movement_mode: EnemyConstants.MovementMode = EnemyConstants.MovementMode.DIRECT

@export_group("Stats")
@export var speed: float = EnemyConstants.ENEMY_BASE_SPEED
@export var max_health: int = EnemyConstants.ENEMY_BASE_HEALTH
@export var damage: int = EnemyConstants.ENEMY_BASE_DAMAGE
@export var score_value: int = EnemyConstants.ENEMY_BASE_SCORE

@export_group("Visuals")
@export var sprite: Sprite2D
@export var collision_shape: CollisionShape2D

var current_health: int
var is_dead: bool = false
var target: Node2D  # Reference to player
var ai: EnemyAI

func _ready():
	current_health = max_health
	ai = EnemyAI.new(self)
	ai.target = get_node("/root/Game/Player") if get_node("/root/Game/Player") else null
	ai.setup()

func _physics_process(delta: float):
	if is_dead:
		return
	ai.update(delta)
	move_and_slide()

func take_damage(amount: int, from_projectile: Node2D = null):
	if is_dead:
		return

	current_health = max(0, current_health - amount)
	health_changed.emit(current_health, max_health)

	if current_health <= 0:
		die(from_projectile)

	if from_projectile:
		hit.emit(from_projectile)

func die(from_projectile: Node2D = null):
	is_dead = true
	died.emit(score_value)
	if from_projectile and from_projectile.has_method("on_enemy_hit"):
		from_projectile.on_enemy_hit(self)
	queue_free()

func _on_body_entered(body: Node2D):
	if body.is_in_group("player"):
		body.take_damage(damage)
		die()
	elif body.is_in_group("projectile") and body.get_meta("is_player_projectile", false):
		take_damage(body.damage, body)

func _on_visibility_notifier_2d_screen_exited():
	# Despawn if enemy goes off-screen
	if movement_mode == EnemyConstants.MovementMode.DIRECT:
		queue_free()