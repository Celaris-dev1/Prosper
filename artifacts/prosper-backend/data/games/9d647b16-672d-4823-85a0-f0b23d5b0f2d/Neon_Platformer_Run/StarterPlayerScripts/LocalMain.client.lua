--!strict
--[[
	Client Entry Point for Neon Platformer Run
	Handles Input, Local Physics, and UI Updates.
]]

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("PlatformerEvents"))
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")
local rootPart = character:WaitForChild("HumanoidRootPart")

-- Local State
local canDoubleJump = true
local lastDashTime = 0
local currentScore = 0
local currentLives = Config.MaxLives

-- Input Handling
UserInputService.InputBegan:Connect(function(input, gameProcessed)
	if gameProcessed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		Remotes.RequestJump:FireServer()
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		local now = tick()
		if now - lastDashTime >= Config.DashCooldown then
			Remotes.RequestDash:FireServer()
			lastDashTime = now
		end
	end
end)

-- Movement Sync (Visual Feedback)
RunService.RenderStepped:Connect(function()
	if not rootPart then return end
	
	-- Visual Dash Effect
	if tick() - lastDashTime < Config.DashDuration then
		rootPart.Transparency = 0.5
		rootPart.BrickColor = BrickColor.new("Bright violet")
	else
		rootPart.Transparency = 0
		rootPart.BrickColor = BrickColor.new("Bright green")
	end
end)

-- Listen for UI Updates
Remotes.UpdateUI.OnClientEvent:Connect(function(data)
	if data.type == "score" then
		currentScore = data.value
		-- Trigger UI Refresh
		if game:GetService("StarterGui"):GetCore("ScoreBoard") then
			-- Custom HUD logic handled in PlatformerHUD
		end
	elseif data.type == "lives" then
		currentLives = data.value
	end
end)

-- Character Added Handler
player.CharacterAdded:Connect(function(newChar)
	character = newChar
	humanoid = character:WaitForChild("Humanoid")
	rootPart = character:WaitForChild("HumanoidRootPart")
	canDoubleJump = true
end)

print("Neon Platformer Run Client Initialized")