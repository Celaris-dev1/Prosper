extends Label

# Score Display - Shows the player's current score

signal score_updated(new_score: int)

@export var score: int = 0:
    set(value):
        score = value
        update_display()
        emit_signal("score_updated", score)

func _ready():
    if not get_theme_font("font", "Font"):
        push_error("Missing font for ScoreDisplay")
        return
    update_display()

func update_display():
    text = "SCORE: %d" % score

func _process(_delta):
    pass