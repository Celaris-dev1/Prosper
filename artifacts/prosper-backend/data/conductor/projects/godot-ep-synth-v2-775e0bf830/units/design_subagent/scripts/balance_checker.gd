extends RefCounted
class_name BalanceChecker

## Checks game balance metrics against design thresholds
## Validates wave difficulty, enemy spawn rates, and progression curves

const DesignConstants = preload("res://scripts/design_constants.gd")

enum BalanceStatus { BALANCED, SLIGHTLY_UNBALANCED, UNBALANCED, CRITICALLY_UNBALANCED }

class BalanceReport:
	var status: BalanceStatus
	var metrics: Dictionary = {}
	var issues: Array = []

	func _init(stat: BalanceStatus, met: Dictionary, iss: Array):
		status = stat
		metrics = met
		issues = iss

	func to_dict() -> Dictionary:
		return {
			"status": BalanceStatus.keys()[status],
			"metrics": metrics,
			"issues": issues
		}

func check_wave_balance(wave_number: int) -> BalanceReport:
	var constants = DesignConstants.new()
	var wave_const = constants.get_constants_dict()["wave"]
	var enemy_const = constants.get_constants_dict()["enemy"]
	var player_const = constants.get_constants_dict()["player"]

	var issues: Array = []
	var metrics: Dictionary = {}

	# Calculate expected enemies for this wave
	var expected_enemies = wave_const["base_enemies"] + (wave_number - 1) * wave_const["enemy_increment"]
	var difficulty_multiplier = pow(wave_const["difficulty_multiplier"], wave_number - 1)

	# Calculate enemy stats for this wave
	var enemy_health = int(enemy_const["base_health"] * difficulty_multiplier)
	var enemy_damage = int(enemy_const["base_damage"] * difficulty_multiplier)
	var enemy_speed = enemy_const["base_speed"] * difficulty_multiplier

	# Calculate player stats (assuming no upgrades for baseline)
	var player_health = player_const["base_health"]
	var player_damage = player_const["base_damage"]
	var player_fire_rate = player_const["base_fire_rate"]

	# Metrics calculations
	var time_to_kill_player = ceil(float(player_health) / enemy_damage) * player_fire_rate
	var time_to_kill_enemy = ceil(float(enemy_health) / player_damage) * (1.0 / player_fire_rate)
	var damage_per_second_to_player = (enemy_damage / time_to_kill_player) * expected_enemies
	var damage_per_second_to_enemies = (player_damage / time_to_kill_enemy) * wave_const["max_concurrent"]

	metrics = {
		"wave_number": wave_number,
		"expected_enemies": expected_enemies,
		"difficulty_multiplier": difficulty_multiplier,
		"enemy_health": enemy_health,
		"enemy_damage": enemy_damage,
		"enemy_speed": enemy_speed,
		"time_to_kill_player": time_to_kill_player,
		"time_to_kill_enemy": time_to_kill_enemy,
		"dps_to_player": damage_per_second_to_player,
		"dps_to_enemies": damage_per_second_to_enemies,
		"balance_ratio": damage_per_second_to_enemies / max(damage_per_second_to_player, 0.001)
	}

	# Check for balance issues
	var status = BalanceStatus.BALANCED

	# Check if enemies are too strong
	if damage_per_second_to_player > player_health * 0.3:  # More than 30% of health per second
		issues.append({
			"type": "player_survivability",
			"message": "Player takes too much damage per second in wave %d" % wave_number,
			"severity": "high",
			"value": damage_per_second_to_player,
			"threshold": player_health * 0.3
		})
		status = BalanceStatus.UNBALANCED

	# Check if enemies are too weak
	if damage_per_second_to_enemies < enemy_health * 0.1:  # Less than 10% of enemy health per second
		issues.append({
			"type": "enemy_survivability",
			"message": "Enemies die too quickly in wave %d" % wave_number,
			"severity": "medium",
			"value": damage_per_second_to_enemies,
			"threshold": enemy_health * 0.1
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED

	# Check balance ratio (ideal is around 1.0)
	var ratio = metrics["balance_ratio"]
	if ratio < 0.5:
		issues.append({
			"type": "balance_ratio",
			"message": "Enemies are significantly stronger than player in wave %d (ratio: %.2f)" % [wave_number, ratio],
			"severity": "high",
			"value": ratio,
			"threshold": 0.5
		})
		status = BalanceStatus.UNBALANCED
	elif ratio > 2.0:
		issues.append({
			"type": "balance_ratio",
			"message": "Player is significantly stronger than enemies in wave %d (ratio: %.2f)" % [wave_number, ratio],
			"severity": "medium",
			"value": ratio,
			"threshold": 2.0
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED

	# Check wave duration
	var wave_duration = expected_enemies * wave_const["spawn_interval"]
	if wave_duration < DesignConstants.MIN_WAVE_DURATION:
		issues.append({
			"type": "wave_duration",
			"message": "Wave %d duration too short (%.1f seconds)" % [wave_number, wave_duration],
			"severity": "medium",
			"value": wave_duration,
			"threshold": DesignConstants.MIN_WAVE_DURATION
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED
	elif wave_duration > DesignConstants.MAX_WAVE_DURATION:
		issues.append({
			"type": "wave_duration",
			"message": "Wave %d duration too long (%.1f seconds)" % [wave_number, wave_duration],
			"severity": "medium",
			"value": wave_duration,
			"threshold": DesignConstants.MAX_WAVE_DURATION
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED

	return BalanceReport.new(status, metrics, issues)

func check_boss_balance() -> BalanceReport:
	var constants = DesignConstants.new()
	var boss = constants.get_constants_dict()["boss"]
	var player = constants.get_constants_dict()["player"]
	var wave = constants.get_constants_dict()["wave"]

	var issues: Array = []
	var metrics: Dictionary = {}

	# Calculate time to kill boss (assuming player has no upgrades)
	var time_to_kill_boss = ceil(float(boss["health"]) / player["base_damage"]) * player["base_fire_rate"]
	var boss_dps = boss["damage"] / boss["attack_interval"]

	metrics = {
		"boss_health": boss["health"],
		"boss_damage": boss["damage"],
		"boss_attack_interval": boss["attack_interval"],
		"time_to_kill_boss": time_to_kill_boss,
		"boss_dps": boss_dps,
		"player_health": player["base_health"],
		"player_damage": player["base_damage"],
		"player_fire_rate": player["base_fire_rate"]
	}

	var status = BalanceStatus.BALANCED

	# Check if boss is too strong
	if boss_dps > player["base_health"] * 0.5:  # More than 50% of health per second
		issues.append({
			"type": "boss_damage",
			"message": "Boss deals too much damage per second (%.1f)" % boss_dps,
			"severity": "high",
			"value": boss_dps,
			"threshold": player["base_health"] * 0.5
		})
		status = BalanceStatus.UNBALANCED

	# Check if boss takes too long to kill
	if time_to_kill_boss > 60.0:  # More than 60 seconds
		issues.append({
			"type": "boss_duration",
			"message": "Boss takes too long to kill (%.1f seconds)" % time_to_kill_boss,
			"severity": "medium",
			"value": time_to_kill_boss,
			"threshold": 60.0
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED

	# Check if boss is too easy
	if time_to_kill_boss < 10.0:  # Less than 10 seconds
		issues.append({
			"type": "boss_duration",
			"message": "Boss dies too quickly (%.1f seconds)" % time_to_kill_boss,
			"severity": "medium",
			"value": time_to_kill_boss,
			"threshold": 10.0
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED

	return BalanceReport.new(status, metrics, issues)

func check_progression_balance(max_wave: int = 10) -> BalanceReport:
	var issues: Array = []
	var metrics: Dictionary = {}
	var status = BalanceStatus.BALANCED

	var constants = DesignConstants.new()
	var wave_const = constants.get_constants_dict()["wave"]
	var progression = constants.get_constants_dict()["progression"]

	# Calculate total score potential
	var total_enemy_score = 0
	var total_enemies = 0
	for i in range(max_wave):
		var enemies = wave_const["base_enemies"] + i * wave_const["enemy_increment"]
		total_enemies += enemies
		total_enemy_score += enemies * progression["score_per_enemy"]

	# Add boss score (assuming one boss at wave max_wave)
	total_enemy_score += progression["score_per_boss"]

	# Calculate upgrade costs (simplified - assuming linear progression)
	var upgrade_costs: Array = []
	var current_cost = 100  # Base upgrade cost
	for i in range(10):  # Check first 10 upgrades
		upgrade_costs.append(current_cost)
		current_cost = int(current_cost * progression["upgrade_cost_multiplier"])

	var total_upgrade_cost = sum(upgrade_costs)

	metrics = {
		"max_wave": max_wave,
		"total_enemies": total_enemies,
		"total_score_potential": total_enemy_score,
		"total_upgrade_cost": total_upgrade_cost,
		"upgrade_costs": upgrade_costs,
		"score_to_cost_ratio": total_enemy_score / max(total_upgrade_cost, 1)
	}

	# Check if players can afford upgrades
	if metrics["score_to_cost_ratio"] < 0.5:
		issues.append({
			"type": "progression_affordability",
			"message": "Players may not earn enough score to afford upgrades (ratio: %.2f)" % metrics["score_to_cost_ratio"],
			"severity": "high",
			"value": metrics["score_to_cost_ratio"],
			"threshold": 0.5
		})
		status = BalanceStatus.UNBALANCED
	elif metrics["score_to_cost_ratio"] < 1.0:
		issues.append({
			"type": "progression_affordability",
			"message": "Players may struggle to afford all upgrades (ratio: %.2f)" % metrics["score_to_cost_ratio"],
			"severity": "medium",
			"value": metrics["score_to_cost_ratio"],
			"threshold": 1.0
		})
		if status == BalanceStatus.BALANCED:
			status = BalanceStatus.SLIGHTLY_UNBALANCED

	return BalanceReport.new(status, metrics, issues)