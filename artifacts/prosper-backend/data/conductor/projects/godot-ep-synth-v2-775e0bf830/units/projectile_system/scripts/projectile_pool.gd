extends Node
class_name ProjectilePool

# Projectile pooling system for Godot Ep Synth V2
# Manages reuse of projectile instances to avoid instantiation overhead

@export var projectile_scene: PackedScene
@export var initial_size: int = ProjectileConstants.POOL_INITIAL_SIZE
@export var max_size: int = ProjectileConstants.POOL_MAX_SIZE

var active_projectiles: Array[Projectile] = []
var inactive_projectiles: Array[Projectile] = []

func _ready() -> void:
	_prewarm_pool()

func _prewarm_pool() -> void:
	for i in range(initial_size):
		var projectile := _create_projectile()
		inactive_projectiles.append(projectile)

func _create_projectile() -> Projectile:
	var projectile := projectile_scene.instantiate()
	projectile.pool = self
	projectile.visible = false
	projectile.is_active = false
	add_child(projectile)
	return projectile

func get_projectile() -> Projectile:
	if inactive_projectiles.size() > 0:
		var projectile := inactive_projectiles.pop_back()
		active_projectiles.append(projectile)
		return projectile
	elif active_projectiles.size() + inactive_projectiles.size() < max_size:
		var projectile := _create_projectile()
		active_projectiles.append(projectile)
		return projectile
	else:
		# Pool is full, return the oldest active projectile (simple recycling)
		var oldest := active_projectiles.pop_front()
		inactive_projectiles.append(oldest)
		oldest._deactivate()
		return get_projectile()

func return_projectile(projectile: Projectile) -> void:
	if active_projectiles.has(projectile):
		active_projectiles.erase(projectile)
	inactive_projectiles.append(projectile)
	projectile.visible = false

func spawn_projectile(position: Vector2, direction: Vector2, type: ProjectileConstants.ProjectileType, damage: int, speed: float) -> Projectile:
	var projectile := get_projectile()
	projectile.global_position = position
	projectile.activate(direction, type, damage, speed)
	return projectile

func cleanup_all() -> void:
	for projectile in active_projectiles:
		projectile._deactivate()
	active_projectiles.clear()
	for projectile in inactive_projectiles:
		projectile.queue_free()
	inactive_projectiles.clear()