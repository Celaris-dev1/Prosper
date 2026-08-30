extends Node
class_name ProjectilePool

# Projectile object pool for Godot Ep Synth V2
# Manages reuse of projectile instances for performance

const Projectile = preload("res://scripts/projectile_system/projectile.gd")
const ProjectileConstants = preload("res://scripts/projectile_system/projectile_constants.gd")
signal pool_exhausted

@export var projectile_scene: PackedScene
@export var initial_size: int = ProjectileConstants.POOL_INITIAL_SIZE
@export var max_size: int = ProjectileConstants.POOL_MAX_SIZE

var _pool: Array[Projectile] = []
var _active_projectiles: Array[Projectile] = []

func _ready() -> void:
	# Pre-initialize the pool
	_initialize_pool()

func _initialize_pool() -> void:
	for i in range(initial_size):
		var projectile = _create_projectile()
		_pool.append(projectile)

func _create_projectile() -> Projectile:
	var projectile = projectile_scene.instantiate()
	add_child(projectile)
	projectile.deactivate()
	projectile.lifetime_expired.connect(_on_projectile_lifetime_expired)
	projectile.hit.connect(_on_projectile_hit)
	return projectile

func get_projectile() -> Projectile:
	if _pool.size() > 0:
		var projectile = _pool.pop_back()
		_active_projectiles.append(projectile)
		return projectile
	elif _active_projectiles.size() + _pool.size() < max_size:
		# Create new projectile if under max size
		var projectile = _create_projectile()
		_active_projectiles.append(projectile)
		return projectile
	else:
		# Pool exhausted
		pool_exhausted.emit()
		return null

func return_projectile(projectile: Projectile) -> void:
	if projectile in _active_projectiles:
		_active_projectiles.erase(projectile)
		_pool.append(projectile)
		projectile.deactivate()

func _on_projectile_lifetime_expired() -> void:
	# Called when a projectile's lifetime expires
	# The projectile is already deactivated by its own script
	pass  # Handled by return_projectile in the collision system

func _on_projectile_hit(body: Node2D, damage: int) -> void:
	# Called when a projectile hits something
	# The projectile is already deactivated by its own script
	pass  # Handled by return_projectile in the collision system

func cleanup_all() -> void:
	# Return all active projectiles to the pool
	for projectile in _active_projectiles:
		projectile.deactivate()
	_pool += _active_projectiles
	_active_projectiles.clear()