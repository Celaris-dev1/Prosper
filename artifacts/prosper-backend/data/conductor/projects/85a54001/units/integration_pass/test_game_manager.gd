extends Node

# Simple integration test for GameManager.
# Run this script from the editor to verify basic functionality.

func _ready() -> void:
	var gm = preload("res://game_manager.gd").new()
	add_child(gm)

	# Capture the signal emission.
	var signal_received = false
	var received_score = -1
	gm.connect("score_updated", func(new_score):
		signal_received = true
		received_score = new_score
	)

	# Initial score should be 0.
	assert(gm.score == 0, "Initial score is not zero.")

	# Increment score.
	gm.add_score(5)

	# Verify internal state.
	assert(gm.score == 5, "Score after add_score(5) should be 5.")
	assert(signal_received, "score_updated signal was not emitted.")
	assert(received_score == 5, "Signal payload does not match expected score.")

	print("All GameManager tests passed.")