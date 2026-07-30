--!strict
--[[
	Configuration Module for Neon Platformer Run
	Defines physics constants, game settings, and design spec colors.
]]

local Config = {}

-- Physics Constants
Config.Gravity = 196.2 -- Standard Roblox Gravity
Config.JumpPower = 50
Config.DoubleJumpPower = 40
Config.DashSpeed = 60
Config.DashDuration = 0.2
Config.DashCooldown = 1.5

-- Gameplay Constants
Config.MaxLives = 3
Config.ScorePerCollectible = 100
Config.CheckpointDistance = 50 -- Distance threshold for checkpoint update

-- Design Spec Palette (Neon Theme)
Config.Colors = {
	Primary = Color3.fromHex("#08F7FE"),
	Secondary = Color3.fromHex("#FE53BB"),
	Background = Color3.fromHex("#212121"),
	Surface = Color3.fromHex("#333333"),
	Text = Color3.fromHex("#FFFFFF"),
	TextMuted = Color3.fromHex("#AAAAAA"),
	Danger = Color3.fromHex("#FF3737"),
	Success = Color3.fromHex("#34C759"),
	HudBg = Color3.fromHex("#00000088"),
	HudText = Color3.fromHex("#FFFFFF"),
}

-- Font Settings
Config.Fonts = {
	Primary = Enum.Font.Arial,
	Mono = Enum.Font.JetBrainsMono,
}

-- HUD Layout Dimensions
Config.HUD = {
	TopLeftOffset = Vector2.new(20, 20),
	TopRightOffset = Vector2.new(-20, 20),
	TopCenterOffset = Vector2.new(0, 20),
	BottomCenterOffset = Vector2.new(0, -20),
	BottomRightOffset = Vector2.new(-20, -20),
	FontSizeHud = 18,
	FontSizeTitle = 36,
}

return Config