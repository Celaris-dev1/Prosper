extends Area2D

# Projectile node for Godot Ep Synth V2
# Handles individual projectile behavior including movement and collision

const ProjectileConstants = preload("res://scripts/projectile_system/projectile_constants.gd")
signal hit(body: Node2D, damage: int)
signal despawned

@export var speed: float = ProjectileConstants.DEFAULT_SPEED
@export var lifetime: float = ProjectileConstants.DEFAULT_LIFETIME
@export var damage: int = ProjectileConstants.DEFAULT_DAMAGE
@export var projectile_type: ProjectileConstants.ProjectileType = ProjectileConstants.ProjectileType.PLAYER

@onready var sprite: Sprite2D = $Sprite2D
@onready var collision_shape: CollisionShape2D = $CollisionShape2D

var direction: Vector2 = Vector2.RIGHT
var time_alive: float = 0.0
var is_active: bool = false

func _ready() -> void:
	_setup_visuals()
	_setup_collision()
	reset()

func _setup_visuals() -> void:
	match projectile_type:
		ProjectileConstants.ProjectileType.PLAYER:
			sprite.color = ProjectileConstants.DEFAULT_COLOR_PLAYER
		ProjectileConstants.ProjectileType.ENEMY:
			sprite.color = ProjectileConstants.DEFAULT_COLOR_ENEMY
		ProjectileConstants.ProjectileType.BOSS:
			sprite.color = ProjectileConstants.DEFAULT_COLOR_BOSS
	sprite.visible = false

func _setup_collision() -> void:
	collision_shape.shape = RectangleShape2D.new()
	collision_shape.shape.size = ProjectileConstants.DEFAULT_SIZE
	_set_collision_layers()

func _set_collision_layers() -> void:
	match projectile_type:
		ProjectileConstants.ProjectileType.PLAYER:
			collision_layer = ProjectileConstants.PROJECTILE_COLLISION_LAYER
			collision_mask = (ProjectileConstants.PROJECTILE_COLLISION_MASK_ENEMY |
			                  ProjectileConstants.PROJECTILE_COLLISION_MASK_WORLD)
		ProjectileConstants.ProjectileType.ENEMY, ProjectileConstants.ProjectileType.BOSS:
			collision_layer = ProjectileConstants.PROJECTILE_COLLISION_LAYER
			collision_mask = (ProjectileConstants.PROJECTILE_COLLISION_MASK_PLAYER |
			                  ProjectileConstants.PROJECTILE_COLLISION_MASK_WORLD)

func _process(delta: float) -> void:
	if not is_active:
		return

	time_alive += delta
	if time_alive >= lifetime:
		_despawn()
		return

	position += direction * speed * delta

func _on_body_entered(body: Node2D) -> void:
	if not is_active:
		return

	# Prevent self-collision with shooter
	if body.is_in_group("projectile_ignore_" + str(projectile_type)):
		return

	# Emit hit signal before despawning to allow damage processing
	hit.emit(body, damage)
	_despawn()

func reset() -> void:
	is_active = false
	sprite.visible = false
	time_alive = 0.0
	position = Vector2.ZERO
	direction = Vector2.RIGHT

func spawn(origin: Vector2, new_direction: Vector2) -> void:
	# Validate direction to avoid zero vector
	if new_direction.length_squared() < 0.0001:
		new_direction = Vector2.RIGHT

	direction = new_direction.normalized()
	position = origin
	is_active = true
	sprite.visible = true
	time_alive = 0.0

func _despawn() -> void:
	if not is_active:
		return

	is_active = false
	sprite.visible = false
	despawned.emit()