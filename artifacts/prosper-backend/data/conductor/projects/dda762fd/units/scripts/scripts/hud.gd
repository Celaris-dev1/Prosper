extends Control

var score_label: Label
var lives_label: Label

func _ready() -> void:
    # Build UI
    var vbox = VBoxContainer.new()
    vbox.set_anchors_preset(Control.PRESET_TOP_LEFT)
    vbox.position = Vector2(20, 20)
    add_child(vbox)
    
    score_label = Label.new()
    score_label.text = "Score: 0"
    vbox.add_child(score_label)
    
    lives_label = Label.new()
    lives_label.text = "Lives: 3"
    vbox.add_child(lives_label)

func set_score(score: int) -> void:
    score_label.text = "Score: %d" % score

func set_lives(lives: int) -> void:
    lives_label.text = "Lives: %d" % lives