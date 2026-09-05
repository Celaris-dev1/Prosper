extends Node

# Preload the GameManager script and instantiate it at runtime.
const GameManagerScene := preload("res://game_manager.gd")

func _ready() -> void:
	# Instantiate and add the GameManager to the scene tree.
	var game_manager = GameManagerScene.new()
	add_child(game_manager)

	# Simple on‑screen score display using a Label node.
	var score_label = Label.new()
	score_label.name = "ScoreLabel"
	score_label.text = "Score: 0"
	score_label.anchor_left = 0.0
	score_label.anchor_top = 0.0
	score_label.anchor_right = 0.0
	score_label.anchor_bottom = 0.0
	score_label.margin_left = 10
	score_label.margin_top = 10
	add_child(score_label)

	# Connect the GameManager's score signal to update the label.
	game_manager.connect("score_updated", Callable(self, "_on_score_updated"))

func _on_score_updated(new_score: int) -> void:
	var label = get_node_or_null("ScoreLabel")
	if label:
		label.text = "Score: %d" % new_score