extends RefCounted

## Manages player state including:
## - Health and damage handling
## - Invincibility frames after hit
## - Score tracking

## Current health
@export var max_health: int = 100
var health: int
## Invincibility state
var is_invincible: bool = false
## Timer for invincibility frames
var invincibility_timer: float = 0.0
## Duration of invincibility after hit (seconds)
@export var invincibility_duration: float = 1.5
## Current score
var score: int = 0

## Emitted when health changes
signal health_changed(new_health: int, old_health: int)
## Emitted when invincibility state changes
signal invincibility_changed(is_invulnerable: bool)
## Emitted when player dies
signal died

func _init() -> void:
	health = max_health

## Update state (call every frame)
func update_state(delta: float) -> void:
	if is_invincible:
		invincibility_timer -= delta
		if invincibility_timer <= 0:
			is_invincible = false
			invincibility_changed.emit(false)

## Take damage from an enemy
func take_damage(amount: int) -> void:
	if is_invincible:
		return

	var old_health: int = health
	health = max(0, health - amount)

	health_changed.emit(health, old_health)

	if health <= 0:
		died.emit()
	else:
		# Start invincibility frames
		is_invincible = true
		invincibility_timer = invincibility_duration
		invincibility_changed.emit(true)

## Heal the player
func heal(amount: int) -> void:
	var old_health: int = health
	health = min(max_health, health + amount)
	health_changed.emit(health, old_health)

## Add to player's score
func add_score(points: int) -> void:
	score += points

## Reset state to initial values
func reset() -> void:
	health = max_health
	is_invincible = false
	invincibility_timer = 0.0
	score = 0
	invincibility_changed.emit(false)