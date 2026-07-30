local Config = {}

-- Colors from Design Spec
Config.COLORS = {
	primary = Color3.fromHex("#3498db"),
	secondary = Color3.fromHex("#f1c40f"),
	background = Color3.fromHex("#1a1d23"),
	surface = Color3.fromHex("#2c3e50"),
	text = Color3.fromHex("#ecf0f1"),
	text_muted = Color3.fromHex("#95a5a6"),
	danger = Color3.fromHex("#e74c3c"),
	success = Color3.fromHex("#2ecc71"),
	hud_bg = Color3.fromHex("#00000088"),
	hud_text = Color3.fromHex("#ffffff"),
	
	-- Game Specific
	enemy = Color3.fromHex("#e74c3c"),
	boss = Color3.fromHex("#8e44ad"),
	playerBullet = Color3.fromHex("#2ecc71"),
	bossBullet = Color3.fromHex("#e74c3c")
}

-- Gameplay Constants
Config.WAVE_SIZE = {5, 8, 10, 12, 15}
Config.SPAWN_INTERVAL = 1.5
Config.ENEMY_SPEED = 0.05
Config.BOSS_SPEED = 0.02
Config.BOSS_HEALTH = 1000
Config.PLAYER_BULLET_SPEED = 50
Config.BOSS_BULLET_SPEED = 30
Config.PLAYER_DAMAGE = 25
Config.BOSS_DAMAGE = 50
Config.SCORE_PER_KILL = 100

-- UI Constants
Config.UI = {
	font_primary = "Arial",
	font_mono = "JetBrains Mono",
	font_size_hud = 20,
	font_size_title = 48
}

return Config