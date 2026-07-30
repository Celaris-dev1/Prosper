extends Node

const SCORE_STORE_NAME = "ArenaShooterScores"
const KILL_STORE_NAME = "ArenaShooterKills"

var score_store: DataStore
var kill_store: DataStore

func _ready():
	score_store = DataStoreService.get_data_store(SCORE_STORE_NAME)
	kill_store = DataStoreService.get_data_store(KILL_STORE_NAME)
	
	get_tree().get_root().connect("node_removed", _on_node_removed)

func save_player_data(player: Player) -> void:
	var user_id = str(player.get_instance_id())
	var score = player.get_attribute("Score") if player.has_method("get_attribute") else 0
	var kills = player.get_attribute("Kills") if player.has_method("get_attribute") else 0
	
	var success = score_store.set_async(user_id, score)
	kill_store.set_async(user_id, kills)

func load_player_data(player: Player) -> void:
	var user_id = str(player.get_instance_id())
	
	var score = score_store.get_async(user_id)
	if score:
		player.set_attribute("Score", score)
	
	var kills = kill_store.get_async(user_id)
	if kills:
		player.set_attribute("Kills", kills)

func _on_node_removed(node: Node) -> void:
	if node is Player:
		save_player_data(node)