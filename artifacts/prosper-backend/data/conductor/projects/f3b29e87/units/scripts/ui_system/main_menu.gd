extends Control

# Main menu screen.
# Assumes there is a Button named "StartButton".

func _ready():
    var start_button = get_node_or_null("StartButton")
    if start_button:
        start_button.connect("pressed", Callable(self, "_on_start_pressed"))

func _on_start_pressed():
    # Call the UI manager to start the game
    var ui_manager = get_node("/root/UIManager")
    if ui_manager:
        ui_manager.start_game()