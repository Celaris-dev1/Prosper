extends RefCounted
class_name Gear

enum GearType {ROPE, CARABINER, HELMET, ICE_AXE, PITON}

@export var type: GearType
@export var base_value: int = 100
@export var multiplier: float = 1.0

func _init(gear_type: GearType, value: int = 100, mult: float = 1.0) -> void:
    type = gear_type
    base_value = value
    multiplier = mult

func get_value() -> int:
    return int(base_value * multiplier)

func to_dict() -> Dictionary:
    return {
        "type": type,
        "base_value": base_value,
        "multiplier": multiplier
    }

func from_dict(data: Dictionary) -> Gear:
    var gear = Gear.new()
    gear.type = data.get("type", GearType.ROPE)
    gear.base_value = data.get("base_value", 100)
    gear.multiplier = data.get("multiplier", 1.0)
    return gear