--[=[
	@module LocalMain
	Client-side character control, input handling, and visual feedback.
]=]

local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlatformerEvents = require(ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")
local rootPart = character:WaitForChild("HumanoidRootPart")

local canJump = true
local jumpCount = 0
local maxJumps = 2
local isDashing = false
local dashCooldown = 0

local function OnTouchBegan(part: BasePart, touchObject: BasePart)
	if touchObject.Name == "Collectible" then
		PlatformerEvents.FireClient("CollectItem", part.Name)
	end
end

character.ChildAdded:Connect(function(child)
	if child:IsA("BasePart") then
		child.Touched:Connect(OnTouchBegan)
	end
end)

UserInputService.InputBegan:Connect(function(input, gameProcessed)
	if gameProcessed then return end

	if input.KeyCode == Enum.KeyCode.Space then
		if canJump and jumpCount < maxJumps then
			jumpCount += 1
			canJump = false
			PlatformerEvents.FireClient("Jump")
			
			task.delay(0.5, function()
				canJump = true
				jumpCount = 0
			end)
		end
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		if not isDashing then
			isDashing = true
			dashCooldown = 1.5
			PlatformerEvents.FireClient("Dash", Vector3.new(-1, 0, 0)) -- Default left dash
		end
	end
end)

RunService.RenderStepped:Connect(function(dt)
	if isDashing then
		dashCooldown -= dt
		if dashCooldown <= 0 then
			isDashing = false
		end
	end
end)

-- Listen for updates
PlatformerEvents.Get("UpdateScore").OnClientEvent:Connect(function(score)
	-- Update UI via ScreenGui reference
	local hud = script.Parent.Parent.StarterGui:FindFirstChild("PlatformerHUD")
	if hud then
		local scoreLabel = hud:FindFirstChild("ScoreLabel")
		if scoreLabel then
			scoreLabel.Text = "Score: " .. tostring(score)
		end
	end
end)

PlatformerEvents.Get("LevelUp").OnClientEvent:Connect(function(level)
	local hud = script.Parent.Parent.StarterGui:FindFirstChild("PlatformerHUD")
	if hud then
		local levelLabel = hud:FindFirstChild("LevelLabel")
		if levelLabel then
			levelLabel.Text = "Level: " .. tostring(level)
		end
	end
end)

-- Initial setup
humanoid.JumpPower = Config.Physics.JumpPower