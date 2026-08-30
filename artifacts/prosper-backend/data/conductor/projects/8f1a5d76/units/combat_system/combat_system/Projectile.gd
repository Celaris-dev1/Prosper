extends KinematicBody2D

var velocity = Vector2()
var damage = 1
var speed = 500

func _physics_process(delta):
    move_and_slide(velocity)

func init(direction, position, dmg=1, spd=500):
    velocity = direction * spd
    damage = dmg
    position = position
    if velocity.x != 0:
        $Sprite.flip_h = (velocity.x < 0)
    $CollisionShape2D.disabled = false
    $Sprite.visible = true

func _on_VisibilityNotifier2D_screen_exited():
    queue_free()