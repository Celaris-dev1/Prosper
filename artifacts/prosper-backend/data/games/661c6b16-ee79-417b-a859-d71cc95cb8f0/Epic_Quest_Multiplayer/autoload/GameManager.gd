extends Node

signal quest_started(quest_id: String)
signal quest_completed(quest_id: String)
signal quest_failed(quest_id: String)
signal player_level_up(new_level: int)
signal player_stats_changed(stats: Dictionary)

var current_party: Array[Node] = []
var active_quest: Dictionary = {}
var player_stats: Dictionary = {
	"level": 1,
	"xp": 0,
	"max_xp": 100,
	"hp": 100,
	"max_hp": 100,
	"mp": 50,
	"max_mp": 50,
	"strength": 10,
	"intelligence": 10,
	"dexterity": 10
}

func _ready() -> void:
	load_game_state()

func join_party(player_node: Node) -> void:
	if not current_party.has(player_node):
		current_party.append(player_node)
		print("Player joined party.")
		player_node.connect("player_died", _on_player_died)

func leave_party(player_node: Node) -> void:
	if current_party.has(player_node):
		current_party.erase(player_node)
		print("Player left party.")

func start_quest(quest_id: String, title: String, objective: String) -> void:
	active_quest = {
		"id": quest_id,
		"title": title,
		"objective": objective,
		"completed": false
	}
	quest_started.emit(quest_id)
	save_game_state()

func complete_quest(quest_id: String) -> void:
	if active_quest.get("id") == quest_id:
		active_quest["completed"] = true
		quest_completed.emit(quest_id)
		give_rewards()
		save_game_state()

func give_rewards() -> void:
	var reward_xp = 50
	var reward_gold = 100
	add_xp(reward_xp)
	player_stats["gold"] = player_stats.get("gold", 0) + reward_gold
	player_stats_changed.emit(player_stats)

func add_xp(amount: int) -> void:
	player_stats["xp"] += amount
	while player_stats["xp"] >= player_stats["max_xp"]:
		player_stats["xp"] -= player_stats["max_xp"]
		player_stats["level"] += 1
		player_stats["max_xp"] = int(player_stats["max_xp"] * 1.5)
		player_stats["max_hp"] += 10
		player_stats["max_mp"] += 5
		player_level_up.emit(player_stats["level"])

func take_damage(amount: int) -> void:
	player_stats["hp"] = max(0, player_stats["hp"] - amount)
	player_stats_changed.emit(player_stats)
	if player_stats["hp"] <= 0:
		despawn_player()

func despawn_player() -> void:
	for p in current_party:
		p.queue_free()
	current_party.clear()

func save_game_state() -> void:
	GetTree().get_node_or_null("SaveManager").save_game(player_stats, active_quest)

func load_game_state() -> void:
	var data = GetTree().get_node_or_null("SaveManager").load_game()
	if data:
		player_stats = data.get("stats", player_stats)
		active_quest = data.get("quest", {})
		player_stats_changed.emit(player_stats)