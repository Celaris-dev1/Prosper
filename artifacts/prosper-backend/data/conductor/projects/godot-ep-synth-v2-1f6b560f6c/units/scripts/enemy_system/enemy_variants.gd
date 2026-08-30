extends RefCounted

class_name EnemyVariant

const Enemy = preload("res://scripts/enemy_system/enemy.gd")
enum VariantType { FAST, TANKY, STANDARD }

var type: VariantType = VariantType.STANDARD

func apply_variant(enemy: Enemy):
	match type:
		VariantType.FAST:
			enemy.speed = 200.0
			enemy.health = 50
			enemy.damage = 5
			enemy.sprite.modulate = Color(1, 0, 0) # Red for fast
		VariantType.TANKY:
			enemy.speed = 50.0
			enemy.health = 200
			enemy.damage = 20
			enemy.sprite.modulate = Color(0, 0, 1) # Blue for tanky
		VariantType.STANDARD:
			enemy.speed = 100.0
			enemy.health = 100
			enemy.damage = 10
			enemy.sprite.modulate = Color(0, 1, 0) # Green for standard

func set_type(p_type: VariantType):
	type = p_type