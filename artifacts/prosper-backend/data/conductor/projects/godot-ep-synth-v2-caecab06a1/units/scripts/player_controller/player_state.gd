extends RefCounted

## Manages player state including health, invincibility frames, and score.
## Handles hit reactions and state transitions.

signal health_changed(new_health: int)
signal invincibility_started
signal invincibility_ended
signal player_died

@export var max_health: int = 3
@export var invincibility_duration: float = 1.5

var current_health: int
var is_invincible: bool = false
var invincibility_timer: float = 0.0
var score: int = 0

func _init() -> void:
	current_health = max_health
	is_invincible = false
	invincibility_timer = 0.0
	score = 0

## Call this from _process to update timers
func update(delta: float) -> void:
	if is_invincible:
		invincibility_timer -= delta
		if invincibility_timer <= 0.0:
			is_invincible = false
			invincibility_ended.emit()

## Applies damage to the player
func take_damage(amount: int = 1) -> void:
	if is_invincible:
		return

	current_health -= amount
	health_changed.emit(current_health)

	if current_health <= 0:
		player_died.emit()
	else:
		start_invincibility()

## Heals the player
func heal(amount: int = 1) -> void:
	current_health = min(current_health + amount, max_health)
	health_changed.emit(current_health)

## Starts invincibility frames
func start_invincibility() -> void:
	is_invincible = true
	invincibility_timer = invincibility_duration
	invincibility_started.emit()

## Adds to the player's score
func add_score(points: int) -> void:
	score += points

## Returns current health
func get_health() -> int:
	return current_health

## Returns whether the player is currently invincible
func get_is_invincible() -> bool:
	return is_invincible

## Returns current score
func get_score() -> int:
	return score

## Resets the player state
func reset() -> void:
	current_health = max_health
	is_invincible = false
	invincibility_timer = 0.0
	score = 0
	health_changed.emit(current_health)