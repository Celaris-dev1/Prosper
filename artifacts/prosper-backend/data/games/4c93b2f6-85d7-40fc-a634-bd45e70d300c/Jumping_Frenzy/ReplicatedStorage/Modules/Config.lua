--[[
	Config.lua
	Defines game constants and tuning parameters.
]]

local Config = {}

-- Physics & Movement
Config.GRAVITY = 196.2 -- Standard Roblox Gravity
Config.JUMP_POWER = 50 -- Base jump force
Config.DOUBLE_JUMP_POWER = 45
Config.DASH_SPEED = 80
Config.DASH_DURATION = 0.2
CONFIG.DASH_COOLDOWN = 1.0

-- Gameplay
Config.MAX_LIVES = 3
Config.COLLECTABLE_VALUE = 10
Config.LEVEL_TIME_LIMIT = 120 -- Seconds

-- Visuals
Config.FALL_DAMAGE_THRESHOLD = 100 -- Velocity threshold for damage
Config.RESPAWN_DELAY = 2.0

-- UI Colors (Design Spec)
Config.Colors = {
	Primary = Color3.fromHex("#FFC107"),
	Secondary = Color3.fromHex("#8BC34A"),
	Background = Color3.fromHex("#87CEEB"),
	Surface = Color3.fromHex("#FFFFFF"),
	Text = Color3.fromHex("#2C2C2C"),
	TextMuted = Color3.fromHex("#666666"),
	Danger = Color3.fromHex("#FF3737"),
	Success = Color3.fromHex("#32CD32"),
	HudBg = Color3.fromHex("#FFFFFF99"),
	HudText = Color3.fromHex("#1A1A1A")
}

return Config