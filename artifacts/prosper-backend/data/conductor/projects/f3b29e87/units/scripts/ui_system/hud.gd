extends CanvasLayer

# HUD for displaying score and lives.
# Assumes there are Label nodes named "ScoreLabel" and "LivesLabel" as children.

func set_score(score: int):
    var label = get_node_or_null("ScoreLabel")
    if label:
        label.text = "Score: %d" % score

func set_lives(lives: int):
    var label = get_node_or_null("LivesLabel")
    if label:
        label.text = "Lives: %d" % lives