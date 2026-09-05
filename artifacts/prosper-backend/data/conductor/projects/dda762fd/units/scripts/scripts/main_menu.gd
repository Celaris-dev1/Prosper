extends Control

var start_button: Button

func _ready() -> void:
    # Build UI
    var center = CenterContainer.new()
    center.set_anchors_preset(Control.PRESET_FULL_RECT)
    add_child(center)
    
    var vbox = VBoxContainer.new()
    center.add_child(vbox)
    
    var title = Label.new()
    title.text = "Space Tunnel"
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    vbox.add_child(title)
    
    start_button = Button.new()
    start_button.text = "Start Game"
    vbox.add_child(start_button)