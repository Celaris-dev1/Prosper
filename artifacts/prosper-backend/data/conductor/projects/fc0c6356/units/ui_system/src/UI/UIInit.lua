-- UIInit.lua
-- Main entry point for the UI system. Creates a ScreenGui and initializes HUD and Menus.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HUD = require(script.Parent.HUD)
local Menus = require(script.Parent.Menus)

local UIInit = {}

function UIInit.Start()
	local player = Players.LocalPlayer
	if not player then
		warn("[UIInit] LocalPlayer not found; UI not initialized.")
		return
	end

	-- Create a ScreenGui in PlayerGui
	local playerGui = player:WaitForChild("PlayerGui")
	local screenGui = Instance.new("ScreenGui")
	screenGui.Name = "SkyColonyUI"
	screenGui.ResetOnSpawn = false
	screenGui.Parent = playerGui

	-- Initialize HUD and Menus
	local hud = HUD.new(screenGui)
	local menus = Menus.new(screenGui)

	-- Hide HUD initially (menu is shown by Menus)
	hud:SetVisible(false)

	-- Connect to game state changes to show/hide HUD
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local gameStateChanged = gameEvents:FindFirstChild("GameStateChanged")
		if gameStateChanged then
			gameStateChanged.Event:Connect(function(newState)
				if newState == "playing" then
					hud:SetVisible(true)
				else
					hud:SetVisible(false)
				end
			end)
		end
	end

	-- Keep references for debugging or future use
	UIInit.hud = hud
	UIInit.menus = menus
end

return UIInit