--!strict
--[[
	Configuration Module for Jumping Frenzy
	Defines physics values, game constants, and UI settings.
]]

local Config = {}

-- Physics Settings
Config.Gravity = 196.2 -- Standard Roblox Gravity
Config.JumpPower = 50
Config.DoubleJumpPower = 40
Config.DashForce = 60
Config.DashCooldown = 1.5 -- Seconds
Config.MaxLives = 3

-- Gameplay Settings
Config.ScorePerCollectable = 100
Config.TimeBonusPerSecond = 10
Config.LevelDurationWarning = 60 -- Seconds before warning

-- UI Colors (Design Spec Palette)
Config.Colors = {
	Primary = Color3.fromHex("#FFC107"),
	Secondary = Color3.fromHex("#FF9900"),
	Background = Color3.fromHex("#87CEEB"),
	Surface = Color3.fromHex("#FFFFFF"),
	Text = Color3.fromHex("#2C2C2C"),
	TextMuted = Color3.fromHex("#666666"),
	Danger = Color3.fromHex("#FF3737"),
	Success = Color3.fromHex("#34C759"),
	HudBg = Color3.fromHex("#FFFFFF99"),
	HudText = Color3.fromHex("#1A1A1A"),
}

-- UI Settings
Config.Fonts = {
	Primary = "Arial",
	Mono = "JetBrains Mono",
}
Config.FontSizes = {
	Hud = 18,
	Title = 36,
}

return Config