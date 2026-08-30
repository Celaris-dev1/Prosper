extends KinematicBody2D

var health = 1
var speed = 100
var attack_cooldown = 1
var last_attack = 0

func _physics_process(delta):
    # Basic movement towards player (placeholder, enhance with pathfinding)
    var player = get_node("/root/Main/Player")
    if player:
        var direction = (player.position - position).normalized()
        move_and_slide(direction * speed)

func take_damage(amount):
    health -= amount
    if health <= 0:
        queue_free()

func _ready():
    $AttackCooldown.start(attack_cooldown)

func _on_AttackCooldown_timeout():
    # Placeholder attack logic
    var projectile = load("res://combat_system/Projectile.gd").instance()
    projectile.init(Vector2.RIGHT, position)
    add_child(projectile)
    $AttackCooldown.start(attack_cooldown)