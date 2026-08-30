extends RefCounted

## PlayerState: Manages the player's state variables (health, invincibility, etc.)
## Exported as a separate script for clean state management and potential reuse.

# Current health of the player
var health: int = 100
# Maximum health of the player
var max_health: int = 100
# Whether the player is currently invincible
var is_invincible: bool = false
# Timer for invincibility frames (in seconds)
var invincibility_timer: float = 0.0
# Duration of invincibility after hit (in seconds)
const INVINCIBILITY_DURATION: float = 2.0

## Initialize the player state with optional health values
func _init(initial_health: int = 100, initial_max_health: int = 100) -> void:
	health = initial_health
	max_health = initial_max_health

## Take damage and trigger invincibility frames if not already invincible
func take_damage(amount: int) -> void:
	if is_invincible:
		return
	health = max(0, health - amount)
	is_invincible = true
	invincibility_timer = INVINCIBILITY_DURATION

## Heal the player by a specified amount, capped at max_health
func heal(amount: int) -> void:
	health = min(max_health, health + amount)

## Update the invincibility timer (call this every frame)
func update(delta: float) -> void:
	if is_invincible:
		invincibility_timer -= delta
		if invincibility_timer <= 0.0:
			is_invincible = false
			invincibility_timer = 0.0

## Check if the player is alive
func is_alive() -> bool:
	return health > 0