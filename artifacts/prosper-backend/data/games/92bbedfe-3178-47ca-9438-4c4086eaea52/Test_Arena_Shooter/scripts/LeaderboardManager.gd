extends Node

const LEADERBOARD_STORE_NAME = "ArenaShooterLeaderboard"

var leaderboard_store: OrderedDataStore

func _ready():
	leaderboard_store = DataStoreService.get_ordered_data_store(LEADERBOARD_STORE_NAME)

func get_top_scores(limit: int) -> Array:
	var results = leaderboard_store.get_sorted_async(true, limit)
	var scores: Array = []
	
	for entry in results:
		scores.append({
			"user_id": entry.key,
			"score": entry.value
		})
	
	return scores

func update_leaderboard(player: Player) -> void:
	var score = player.get_attribute("Score") if player.has_method("get_attribute") else 0
	leaderboard_store.set_async(str(player.get_instance_id()), score)