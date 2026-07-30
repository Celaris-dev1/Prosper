--[=[
	@module Config
	@description Game constants and configuration values.
]=]

local Config = {}

-- Gameplay Tuning
Config.Wave = {
	BaseSize = 5,
	Increment = 2,
	SpawnDelay = 2, -- Seconds between spawns in a wave
	WaveInterval = 10, -- Seconds between waves
}

Config.Enemy = {
	Health = 50,
	Speed = 12,
	Damage = 10,
	SpawnDistance = 50,
	AggroRange = 40,
}

Config.Player = {
	MaxHealth = 100,
	StartingAmmo = 30,
	ReloadTime = 1.5,
	WeaponDamage = 25,
	WeaponCooldown = 0.2,
}

Config.Score = {
	KillReward = 100,
	WaveClearBonus = 500,
	TimeSurvivedPerSecond = 10,
}

Config.UI = {
	PrimaryColor = Color3.fromHex("#00FFFF"),
	SecondaryColor = Color3.fromHex("#FF6B00"),
	BackgroundColor = Color3.fromHex("#0A0E1A"),
	SurfaceColor = Color3.fromHex("#12172A"),
	TextPrimary = Color3.fromHex("#E8F4FD"),
	TextMuted = Color3.fromHex("#7B8FA8"),
	DangerColor = Color3.fromHex("#FF2244"),
	SuccessColor = Color3.fromHex("#00FF88"),
	HUDBackground = Color3.fromHex("#00000088"),
	HUDText = Color3.fromHex("#00FFFF"),
	Font = Enum.Font.Gotham, -- Fallback for Orbitron
	FontSizeHud = 18,
	FontSizeTitle = 40,
}

return Config