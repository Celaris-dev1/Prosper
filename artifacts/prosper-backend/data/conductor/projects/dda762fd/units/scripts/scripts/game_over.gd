extends Control

var final_score_label: Label
var restart_button: Button
var main_menu_button: Button

func _ready() -> void:
    # Build UI
    var center = CenterContainer.new()
    center.set_anchors_preset(Control.PRESET_FULL_RECT)
    add_child(center)
    
    var vbox = VBoxContainer.new()
    center.add_child(vbox)
    
    var title = Label.new()
    title.text = "Game Over"
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    vbox.add_child(title)
    
    final_score_label = Label.new()
    final_score_label.text = "Final Score: 0"
    final_score_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    vbox.add_child(final_score_label)
    
    restart_button = Button.new()
    restart_button.text = "Restart"
    vbox.add_child(restart_button)
    
    main_menu_button = Button.new()
    main_menu_button.text = "Main Menu"
    vbox.add_child(main_menu_button)

func set_final_score(score: int) -> void:
    final_score_label.text = "Final Score: %d" % score