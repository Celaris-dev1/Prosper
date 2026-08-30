extends Node

func _ready():
    # Connect signals for all projectiles and enemies
    var projectiles = get_tree().get_nodes_in_group("Projectiles")
    for projectile in projectiles:
        projectile.connect("body_entered", self, "_on_Projectile_body_entered")

func _on_Projectile_body_entered(body):
    if body.is_in_group("Enemies"):
        body.take_damage(1)
    elif body.is_in_group("Player"):
        body.take_damage(1)
    queue_free()