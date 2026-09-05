extends Node

signal score_updated(new_score: int)
signal orb_collected()
signal obstacle_hit()

var score: int = 0

func _ready() -> void:
	# Ensure the node can receive area signals from the player.
	if has_node("Player"):
		var player = $Player
		if player.has_signal("body_entered"):
			player.connect("body_entered", Callable(self, "_on_player_body_entered"))

func add_score(amount: int = 1) -> void:
	score += amount
	emit_signal("score_updated", score)

func _on_player_body_entered(body: Node) -> void:
	if body.is_in_group("Orbs"):
		body.queue_free()
		add_score(1)
		emit_signal("orb_collected")
	elif body.is_in_group("Obstacles"):
		emit_signal("obstacle_hit")