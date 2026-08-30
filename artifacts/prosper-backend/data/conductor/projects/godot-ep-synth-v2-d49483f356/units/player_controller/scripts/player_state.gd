extends RefCounted

## PlayerState.gd - Manages the player's state (health, invincibility, etc.)
## Exported to be used by PlayerController and other systems.

# State variables
var health: int = 100
var max_health: int = 100
var is_invincible: bool = false
var invincibility_duration: float = 1.5
var invincibility_timer: float = 0.0
var is_alive: bool = true

# Movement state
var is_moving: bool = false
var current_velocity: Vector2 = Vector2.ZERO

# Signal for state changes
signal health_changed(new_health: int, max_health: int)
signal invincibility_started
signal invincibility_ended
signal player_died

func _init() -> void:
	pass

## Update state (called from PlayerController's _process)
func update(delta: float) -> void:
	if is_invincible:
		invincibility_timer -= delta
		if invincibility_timer <= 0.0:
			is_invincible = false
			invincibility_ended.emit()

## Take damage and trigger invincibility frames
func take_damage(amount: int) -> void:
	if is_invincible or not is_alive:
		return

	health = max(0, health - amount)
	health_changed.emit(health, max_health)

	if health <= 0:
		is_alive = false
		player_died.emit()
	else:
		trigger_invincibility()

## Heal the player
func heal(amount: int) -> void:
	if not is_alive:
		return

	health = min(max_health, health + amount)
	health_changed.emit(health, max_health)

## Trigger invincibility frames
func trigger_invincibility() -> void:
	if is_invincible:
		return

	is_invincible = true
	invincibility_timer = invincibility_duration
	invincibility_started.emit()

## Reset state (e.g., for respawn)
func reset() -> void:
	health = max_health
	is_alive = true
	is_invincible = false
	invincibility_timer = 0.0
	current_velocity = Vector2.ZERO
	is_moving = false