extends Node
class_name GameState

const Constants := preload("res://scripts/game_constants.gd")
const SaveSystem := preload("res://scripts/game_save.gd")

signal state_changed(new_state: Constants.GameState)
signal health_changed(new_health: int)
signal supplies_changed(new_supplies: int)
signal score_changed(new_score: int)
signal wave_changed(new_wave: int)

var current_state: Constants.GameState = Constants.GameState.START
var health: int = Constants.INITIAL_HEALTH
var supplies: int = Constants.INITIAL_SUPPLIES
var score: int = Constants.INITIAL_SCORE
var wave: int = Constants.INITIAL_WAVE
var _save_system: SaveSystem

func _ready() -> void:
	_save_system = SaveSystem.new()
	_save_system.connect("save_completed", self, "_on_save_completed")
	_save_system.connect("load_completed", self, "_on_load_completed")

func start_game() -> void:
	if current_state != Constants.GameState.START:
		return
	current_state = Constants.GameState.GAMEPLAY
	state_changed.emit(current_state)

func end_game() -> void:
	if current_state == Constants.GameState.GAME_OVER:
		return
	current_state = Constants.GameState.GAME_OVER
	state_changed.emit(current_state)

func add_score(points: int) -> void:
	if points < 0:
		return
	score += points
	score_changed.emit(score)

func take_damage(amount: int) -> void:
	if amount < 0:
		return
	health = max(health - amount, Constants.MIN_HEALTH)
	health_changed.emit(health)
	if health <= Constants.MIN_HEALTH:
		end_game()

func use_supplies(amount: int) -> bool:
	if amount < 0 or supplies < amount:
		return false
	supplies -= amount
	supplies_changed.emit(supplies)
	return true

func add_supplies(amount: int) -> void:
	if amount < 0:
		return
	supplies = min(supplies + amount, Constants.MAX_SUPPLIES)
	supplies_changed.emit(supplies)

func repair_wall() -> bool:
	return use_supplies(Constants.REPAIR_COST)

func next_wave() -> void:
	wave += 1
	wave_changed.emit(wave)

func save_game() -> void:
	var state: Dictionary = {
		"health": health,
		"supplies": supplies,
		"score": score,
		"wave": wave,
		"state": current_state
	}
	_save_system.save_game(state)

func load_game() -> void:
	_save_system.load_game()

func _on_save_completed(success: bool, message: String) -> void:
	if not success:
		push_error("Save failed: %s" % message)

func _on_load_completed(success: bool, message: String) -> void:
	if not success:
		push_error("Load failed: %s" % message)
		return
	var loaded_state: Dictionary = _save_system.load_game()
	if loaded_state.is_empty():
		return
	health = loaded_state.get("health", Constants.INITIAL_HEALTH)
	supplies = loaded_state.get("supplies", Constants.INITIAL_SUPPLIES)
	score = loaded_state.get("score", Constants.INITIAL_SCORE)
	wave = loaded_state.get("wave", Constants.INITIAL_WAVE)
	current_state = loaded_state.get("state", Constants.GameState.START)
	state_changed.emit(current_state)
	health_changed.emit(health)
	supplies_changed.emit(supplies)
	score_changed.emit(score)
	wave_changed.emit(wave)