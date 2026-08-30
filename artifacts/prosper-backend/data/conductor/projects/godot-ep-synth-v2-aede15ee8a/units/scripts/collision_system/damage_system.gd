extends RefCounted
class_name DamageSystem

## Handles damage application between entities.
## Uses collision layers to determine valid damage targets.

const HitboxManager = preload("res://scripts/collision_system/hitbox_manager.gd")
signal damage_applied(target: Node2D, amount: float, source: Node2D)
signal entity_destroyed(entity: Node2D)

@onready var hitbox_manager: HitboxManager = HitboxManager.new()
@onready var collision_layers: RefCounted = load("res://scripts/collision_system/collision_layers.gd").new()

func apply_damage(target: Node2D, amount: float, source: Node2D) -> bool:
    if target == null or source == null:
        return false

    # Validate collision layers
    if not _is_valid_damage_target(target, source):
        return false

    # Check hitbox cooldown
    if hitbox_manager.is_on_cooldown(target.get_instance_id()):
        return false

    # Apply damage if target has health
    if target.has_method("take_damage"):
        target.take_damage(amount)
        emit_signal("damage_applied", target, amount, source)

        # Start cooldown for target
        hitbox_manager.start_cooldown(target.get_instance_id())

        # Check if entity was destroyed
        if target.has_method("is_destroyed") and target.is_destroyed():
            emit_signal("entity_destroyed", target)
            return true
        return true
    return false

func _is_valid_damage_target(target: Node2D, source: Node2D) -> bool:
    var source_layer = _get_collision_layer(source)
    var target_layer = _get_collision_layer(target)

    # Player projectiles can damage enemies and boss
    if source_layer == collision_layers.LAYER_PROJECTILE:
        return (target_layer == collision_layers.LAYER_ENEMY or
                target_layer == collision_layers.LAYER_BOSS)

    # Enemy projectiles can damage player
    if source_layer == collision_layers.LAYER_ENEMY or source_layer == collision_layers.LAYER_BOSS:
        return target_layer == collision_layers.LAYER_PLAYER

    # Player can damage enemies/pickups (for collection)
    if source_layer == collision_layers.LAYER_PLAYER:
        return (target_layer == collision_layers.LAYER_ENEMY or
                target_layer == collision_layers.LAYER_PICKUP or
                target_layer == collision_layers.LAYER_BOSS)

    return false

func _get_collision_layer(node: Node2D) -> int:
    if node == null:
        return -1
    var collision_object = node.get_collision_object()
    if collision_object == null:
        return -1
    return collision_object.get_collision_layer()