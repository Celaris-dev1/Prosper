--!strict
--[[
	Neon Leap Adventure - Configuration Module
	Defines game constants, physics values, and design spec colors.
]]

local Config = {}

-- Physics & Movement
Config.Gravity = 196.2 -- Standard Roblox Gravity
Config.JumpPower = 50
Config.DoubleJumpPower = 40
Config.DashSpeed = 80
Config.DashDuration = 0.2
Config.DashCooldown = 1.5
Config.MaxLives = 3
Config.TimeLimit = 120 -- Seconds

-- Collectibles
Config.CollectibleValue = 10
Config.CheckpointRespawnDelay = 3 -- Seconds

-- Design Spec Palette (Hex to Color3)
local function HexToColor(hex: string): Color3
	local hex = hex:gsub("#", "")
	return Color3.fromRGB(tonumber("0x" .. hex:sub(1, 2)), tonumber("0x" .. hex:sub(3, 4)), tonumber("0x" .. hex:sub(5, 6)))
end

Config.Colors = {
	Primary = HexToColor("#00F0FF"),
	Secondary = HexToColor("#FF00FF"),
	Background = HexToColor("#080814"),
	Surface = HexToColor("#151525"),
	Text = HexToColor("#FFFFFF"),
	TextMuted = HexToColor("#AAAAAA"),
	Danger = HexToColor("#FF3333"),
	Success = HexToColor("#33FF55"),
	HudBg = Color3.fromRGB(0, 0, 0),
	HudText = Color3.fromRGB(255, 255, 255),
}

-- UI Settings
Config.UI = {
	FontPrimary = "Segoe UI",
	FontMono = "JetBrains Mono",
	SizeHud = 18,
	SizeTitle = 36,
	HudTransparency = 0.73, -- BB hex alpha
}

return Config