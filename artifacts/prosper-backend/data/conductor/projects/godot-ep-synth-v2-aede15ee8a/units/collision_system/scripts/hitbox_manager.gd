extends RefCounted
class_name HitboxManager

## Manages hitbox cooldowns and collision validation for entities.
## Prevents rapid repeated collisions (e.g., bullet staying inside enemy).

const DEFAULT_COOLDOWN := 0.1  # seconds

var cooldown_timers: Dictionary = {}

func start_cooldown(entity_id: int) -> void:
    cooldown_timers[entity_id] = Time.get_ticks_msec() / 1000.0

func is_on_cooldown(entity_id: int) -> bool:
    if not cooldown_timers.has(entity_id):
        return false
    var elapsed = Time.get_ticks_msec() / 1000.0 - cooldown_timers[entity_id]
    if elapsed >= DEFAULT_COOLDOWN:
        cooldown_timers.erase(entity_id)
        return false
    return true

func clear_cooldown(entity_id: int) -> void:
    cooldown_timers.erase(entity_id)

func validate_hitbox(entity: Node2D) -> bool:
    if entity == null:
        return false
    var collision_shape = entity.find_child("CollisionShape2D", true, false)
    if collision_shape == null:
        return false
    return collision_shape.shape != null