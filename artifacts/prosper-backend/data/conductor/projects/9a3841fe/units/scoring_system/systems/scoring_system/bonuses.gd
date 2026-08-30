extends RefCounted
class_name Bonus

enum BonusType {TIME_BONUS, STAMINA_EFFICIENCY, PERFECT_CLIMB, RISK_BONUS}

@export var type: BonusType
@export var amount: int = 0
@export var condition_met: bool = false

func _init(bonus_type: BonusType, value: int = 0) -> void:
    type = bonus_type
    amount = value

func apply() -> int:
    condition_met = true
    return amount

func reset() -> void:
    condition_met = false

func to_dict() -> Dictionary:
    return {
        "type": type,
        "amount": amount,
        "condition_met": condition_met
    }

func from_dict(data: Dictionary) -> Bonus:
    var bonus = Bonus.new()
    bonus.type = data.get("type", BonusType.TIME_BONUS)
    bonus.amount = data.get("amount", 0)
    bonus.condition_met = data.get("condition_met", false)
    return bonus