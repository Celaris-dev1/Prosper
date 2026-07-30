extends Node

signal hit_received(target_id: int, damage: float, type: String)
signal death_occurred(killer: Player, target: Player)

enum DamageType { Kinetic, Energy, Armor }

var damage_triad = {
	"Kinetic": { Weak = "Energy", Strong = "Armor" },
	"Energy": { Weak = "Armor", Strong = "Kinetic" },
	"Armor": { Weak = "Kinetic", Strong = "Energy" }
}

func get_damage_multiplier(attacker_type: String, defender_type: String) -> float:
	var relation = damage_triad[attacker_type]
	if relation == null: return 1.0
	
	if relation.Strong == defender_type: return 1.5
	if relation.Weak == defender_type: return 0.5
	return 1.0

func calculate_damage(source: Player, target: Player, damage: float, type: String) -> float:
	var multiplier = get_damage_multiplier(type, target.get_attribute("ShipType") as String or "Kinetic")
	return damage * multiplier

func handle_hit(event_data: Dictionary, player: Player):
	var target_id = event_data.get("TargetId", 0)
	var damage = event_data.get("Damage", 0.0)
	var type = event_data.get("Type", "Kinetic")
	
	var target = get_player_by_user_id(target_id)
	if target == null or target.character == null: return
	
	var health = target.character.find_child("Humanoid")
	if health == null: return
	
	var final_damage = calculate_damage(player, target, damage, type)
	health.take_damage(final_damage)
	
	hit_received.emit(target_id, final_damage, type)
	
	if health.health <= 0:
		handle_death(player, target)

func handle_death(killer: Player, target: Player):
	death_occurred.emit(killer, target)
	print("%s was killed by %s" % [target.name, killer.name])

func get_player_by_user_id(user_id: int) -> Player:
	for p in get_tree().get_nodes_in_group("players"):
		if p.user_id == user_id:
			return p
	return null