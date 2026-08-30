extends Node2D

# Castle scene: manages wall integrity, breach events, and repair coordination.
# Emits signals for UI/state updates and delegates breach logic to BreachManager.

signal breach_detected(position: Vector2, severity: float)
signal breach_repaired(position: Vector2)
signal wall_health_updated(health: float, max_health: float)
signal projectile_fired(direction: Vector2)

@export var max_wall_health: float = 1000.0
@export var repair_rate: float = 100.0  # Health per second during repair
@export var repair_cooldown: float = 2.0  # Seconds between repairs at same spot
@export var projectile_speed: float = 600.0
@export var projectile_scene: PackedScene

var current_health: float
var is_repairing: bool = false
var repair_timer: float = 0.0
var last_repair_position: Vector2 = Vector2.INF

@onready var breach_manager: BreachManager = $BreachManager

func _ready() -> void:
	current_health = max_wall_health
	breach_manager.connect("breach_started", _on_breach_started)
	breach_manager.connect("breach_ended", _on_breach_ended)

func _process(delta: float) -> void:
	if is_repairing:
		repair_timer -= delta
		if repair_timer <= 0.0:
			is_repairing = false

func take_damage(amount: float, position: Vector2) -> void:
	current_health = maxf(current_health - amount, 0.0)
	wall_health_updated.emit(current_health, max_wall_health)
	breach_manager.check_breach(position, amount)

func attempt_repair(position: Vector2) -> bool:
	# Prevent repair spamming at the same location
	if position.distance_to(last_repair_position) < 50.0 and is_repairing:
		return false
	if current_health >= max_wall_health:
		return false

	last_repair_position = position
	is_repairing = true
	repair_timer = repair_cooldown

	var heal_amount: float = repair_rate * 0.1  # Small immediate repair
	current_health = minf(current_health + heal_amount, max_wall_health)
	wall_health_updated.emit(current_health, max_wall_health)
	breach_repaired.emit(position)
	return true

func fire_projectile(direction: Vector2) -> void:
	if projectile_scene:
		var projectile = projectile_scene.instantiate()
		projectile.global_position = global_position
		projectile.direction = direction
		projectile.speed = projectile_speed
		get_parent().add_child(projectile)
		projectile_fired.emit(direction)

func _on_breach_started(position: Vector2, severity: float) -> void:
	breach_detected.emit(position, severity)

func _on_breach_ended(position: Vector2) -> void:
	pass  # Handled by BreachManager