-- Crosshair HUD script
-- Dynamic crosshair UI

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local crosshair = script.Parent
local crosshairText = crosshair.TextLabel

-- Set up crosshair display
crosshairText.Text = "Crosshair: " .. Config.wave