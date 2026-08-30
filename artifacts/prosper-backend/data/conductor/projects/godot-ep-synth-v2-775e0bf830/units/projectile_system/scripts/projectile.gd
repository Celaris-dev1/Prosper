extends Area2D
class_name Projectile

# Projectile script for individual projectile behavior
# Handles movement, lifecycle, and basic collision

signal hit(target: Node2D, damage: int)
signal expired

@export var direction: Vector2 = Vector2.RIGHT
@export var speed: float = 400.0
@export var lifetime: float = 2.0
@export var damage: int = 1
@export var projectile_type: ProjectileConstants.ProjectileType = ProjectileConstants.ProjectileType.PLAYER

var time_alive: float = 0.0
var sprite: Sprite2D
var collision_shape: CollisionShape2D

func _ready() -> void:
	sprite = $Sprite2D
	collision_shape = $CollisionShape2D
	_setup_appearance()
	_setup_collision()

func _process(delta: float) -> void:
	time_alive += delta
	if time_alive >= lifetime:
		queue_free()
		expired.emit()
		return

	position += direction * speed * delta
	# Clean up if off-screen (with buffer)
	if not _is_on_screen():
		queue_free()
		expired.emit()

func _setup_appearance() -> void:
	match projectile_type:
		ProjectileConstants.ProjectileType.PLAYER:
			sprite.color = ProjectileConstants.COLOR_PLAYER
			sprite.scale = ProjectileConstants.SPRITE_SCALE_PLAYER
		ProjectileConstants.ProjectileType.ENEMY:
			sprite.color = ProjectileConstants.COLOR_ENEMY
			sprite.scale = ProjectileConstants.SPRITE_SCALE_ENEMY
		ProjectileConstants.ProjectileType.BOSS:
			sprite.color = ProjectileConstants.COLOR_BOSS
			sprite.scale = ProjectileConstants.SPRITE_SCALE_BOSS

func _setup_collision() -> void:
	match projectile_type:
		ProjectileConstants.ProjectileType.PLAYER:
			collision_shape.set_deferred("disabled", false)
			set_collision_mask(ProjectileConstants.COLLISION_MASK_ENEMY | ProjectileConstants.COLLISION_MASK_BOSS)
			set_collision_layer(ProjectileConstants.COLLISION_MASK_PLAYER)
		ProjectileConstants.ProjectileType.ENEMY:
			collision_shape.set_deferred("disabled", false)
			set_collision_mask(ProjectileConstants.COLLISION_MASK_PLAYER)
			set_collision_layer(ProjectileConstants.COLLISION_MASK_ENEMY)
		ProjectileConstants.ProjectileType.BOSS:
			collision_shape.set_deferred("disabled", false)
			set_collision_mask(ProjectileConstants.COLLISION_MASK_PLAYER)
			set_collision_layer(ProjectileConstants.COLLISION_MASK_BOSS)

func _is_on_screen() -> bool:
	var viewport = get_viewport_rect()
	var screen_rect = Rect2(viewport.position, viewport.size)
	var projectile_rect = Rect2(position - sprite.scale * 16, sprite.scale * 32)
	return screen_rect.intersects(projectile_rect)

func reset(direction: Vector2, speed: float, damage: int, type: ProjectileConstants.ProjectileType) -> void:
	self.direction = direction
	self.speed = speed
	self.damage = damage
	self.projectile_type = type
	time_alive = 0.0
	_setup_appearance()
	_setup_collision()
	position = Vector2.ZERO
	visible = true