extends Scene2D

var player_lives = 3
var score = 0

func _ready() -> void:
    # Example: Setup player, enemies, and connect signals
    var player = get_node("Player")
    var enemies = get_tree().get_nodes_in_group("Enemies")
    
    # Simplified example, actual implementation should use the depended units
    player.connect("died", self, "_on_player_died")
    for enemy in enemies:
        enemy.connect("defeated", self, "_on_enemy_defeated")

func _on_player_died() -> void:
    player_lives -= 1
    if player_lives <= 0:
        game_over()
    else:
        respawn_player()

func _on_enemy_defeated() -> void:
    score += 100
    # Update score display

func game_over() -> void:
    # Load game over scene or restart logic
    pass

func respawn_player() -> void:
    # Respawn player logic
    pass