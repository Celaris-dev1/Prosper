extends RefCounted

class_name EnemyMovement

enum MovementType { STRAIGHT, SINE, ZIGZAG, CHASE }

@export var movement_type: MovementType = MovementType.STRAIGHT
@export var base_speed: float = 100.0
@export var direction: Vector2 = Vector2.DOWN
@export var amplitude: float = 50.0
@export var frequency: float = 1.0
@export var target: Node2D = null

var enemy: CharacterBody2D
var time_alive: float = 0.0
var original_direction: Vector2

func _init(enemy_node: CharacterBody2D):
    enemy = enemy_node
    original_direction = direction.normalized()

func update(delta: float):
    if enemy == null:
        return

    time_alive += delta
    var velocity = _calculate_velocity()
    enemy.velocity = velocity
    enemy.move_and_slide()

func _calculate_velocity() -> Vector2:
    match movement_type:
        MovementType.STRAIGHT:
            return original_direction * base_speed
        MovementType.SINE:
            var offset = Vector2(sin(time_alive * frequency) * amplitude, 0)
            return (original_direction * base_speed) + offset
        MovementType.ZIGZAG:
            var zigzag = sin(time_alive * frequency * 2) * amplitude
            return (original_direction * base_speed) + Vector2(zigzag, 0).rotated(original_direction.angle())
        MovementType.CHASE:
            if target != null:
                var direction_to_target = (target.global_position - enemy.global_position).normalized()
                return direction_to_target * base_speed
            return original_direction * base_speed