extends Node

signal score_changed(new_score: int)
signal coin_collected

var score: int = 0
var collected_coins: Set = Set.new()

func _ready():
	pass

func add_score(points: int) -> void:
	score += points
	score_changed.emit(score)

func register_coin(coin_id: String) -> void:
	collected_coins.add(coin_id)

func is_coin_collected(coin_id: String) -> bool:
	return collected_coins.has(coin_id)

func reset() -> void:
	score = 0
	collected_coins.clear()
	score_changed.emit(score)