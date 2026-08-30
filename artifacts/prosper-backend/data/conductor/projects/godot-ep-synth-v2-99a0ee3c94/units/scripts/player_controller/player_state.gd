extends RefCounted

## PlayerState.gd - Manages the player's state (health, invincibility, etc.)
## Exported to be used by PlayerController

# State variables
var health: int = 100
var max_health: int = 100
var is_invincible: bool = false
var invincibility_duration: float = 1.5
var invincibility_timer: float = 0.0
var is_alive: bool = true

# Movement state
var is_moving: bool = false
var current_direction: Vector2 = Vector2.ZERO

# Upgrade state
var speed_multiplier: float = 1.0
var damage_multiplier: float = 1.0

## Initialize state
func _init() -> void:
	reset_state()

## Reset to initial state (e.g., on respawn)
func reset_state() -> void:
	health = max_health
	is_invincible = false
	invincibility_timer = 0.0
	is_alive = true
	speed_multiplier = 1.0
	damage_multiplier = 1.0
	current_direction = Vector2.ZERO
	is_moving = false

## Take damage and trigger invincibility frames
func take_damage(amount: int) -> bool:
	if is_invincible or not is_alive:
		return false

	health -= amount
	if health <= 0:
		health = 0
		is_alive = false
		return true

	is_invincible = true
	invincibility_timer = invincibility_duration
	return true

## Heal the player
func heal(amount: int) -> void:
	health = min(health + amount, max_health)

## Update invincibility timer (call from _process)
func update_invincibility(delta: float) -> void:
	if is_invincible:
		invincibility_timer -= delta
		if invincibility_timer <= 0.0:
			is_invincible = false
			invincibility_timer = 0.0

## Update movement state
func update_movement(direction: Vector2) -> void:
	current_direction = direction
	is_moving = direction.length_squared() > 0.01

## Apply speed upgrade
func apply_speed_upgrade(multiplier: float) -> void:
	speed_multiplier = max(speed_multiplier + multiplier, 1.0)

## Apply damage upgrade
func apply_damage_upgrade(multiplier: float) -> void:
	damage_multiplier += multiplier