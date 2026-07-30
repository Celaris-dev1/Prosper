-- HealthBar HUD script
-- Health bar, wave counter, score UI

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local PlayerData = require(ReplicatedStorage.Modules.PlayerData)

local healthBar = script.Parent
local healthText = healthBar.TextLabel

-- Set up health bar display
healthText.Text = "Health: " .. PlayerData.kills