--!strict
--[[
	Config.lua
	Defines game constants and tuning parameters.
]]

local Config = {}

-- Physics Tuning
Config.JumpPower = 50 -- Base jump force
Config.DoubleJumpPower = 40 -- Force for double jump
Config.DashSpeed = 100 -- Dash velocity
Config.Gravity = 196.2 -- Standard Roblox Gravity
Config.GroundCheckDistance = 2 -- Distance to detect ground

-- Gameplay Values
Config.MaxLives = 3
Config.CollectableValue = 10
Config.LevelTimeLimit = 120 -- Seconds

-- Visuals
Config.ColorPalette = {
	Primary = Color3.fromRGB(255, 140, 0),
	Secondary = Color3.fromRGB(75, 0, 130),
	Background = Color3.fromRGB(30, 144, 255),
	Surface = Color3.fromRGB(240, 240, 240),
	Text = Color3.fromRGB(34, 34, 34),
	TextMuted = Color3.fromRGB(136, 136, 136),
	Danger = Color3.fromRGB(255, 69, 0),
	Success = Color3.fromRGB(50, 205, 50),
	HudBg = Color3.fromRGB(255, 255, 255),
	HudText = Color3.fromRGB(0, 0, 0),
}

return Config