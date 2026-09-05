extends Control

# Game over screen.
# Assumes there is a Label named "FinalScoreLabel" and a Button named "RestartButton".

func _ready():
    var restart_button = get_node_or_null("RestartButton")
    if restart_button:
        restart_button.connect("pressed", Callable(self, "_on_restart_pressed"))

func set_final_score(score: int):
    var label = get_node_or_null("FinalScoreLabel")
    if label:
        label.text = "Final Score: %d" % score

func _on_restart_pressed():
    var ui_manager = get_node("/root/UIManager")
    if ui_manager:
        ui_manager.start_game()