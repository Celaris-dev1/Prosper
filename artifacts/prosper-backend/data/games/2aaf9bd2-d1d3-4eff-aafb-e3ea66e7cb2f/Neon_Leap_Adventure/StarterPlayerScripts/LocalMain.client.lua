--!strict
--[[
	Neon Leap Adventure - Client Controller
	Handles input, movement mechanics (Double Jump, Dash), and UI updates.
]]

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")
local rootPart = character:WaitForChild("HumanoidRootPart")

-- State
local canDoubleJump = true
local isDashing = false
local dashCooldown = 0
local collectibles = 0
local lives = 3
local timeLeft = Config.TimeLimit

-- Input Handling
local jumpPressed = false
local dashPressed = false

local function UpdateMovement(dt: number)
	if not character then return end
	
	-- Gravity Application
	humanoid.FloorMaterial = Enum.Material.Neon
	humanoid.JumpPower = Config.JumpPower
	
	-- Dash Logic
	if dashCooldown > 0 then
		dashCooldown -= dt
	end
	
	if UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2) and dashCooldown <= 0 then
		isDashing = true
		dashCooldown = Config.DashCooldown
		
		-- Apply Dash Force
		local direction = humanoid.MoveDirection.Magnitude > 0 
			and humanoid.MoveDirection.Unit 
			or camera.CFrame.LookVector.Unit
		rootPart.AssemblyLinearVelocity = direction * Config.DashSpeed
		
		task.delay(Config.DashDuration, function()
			isDashing = false
		end)
	end
	
	-- Double Jump Logic
	if humanoid:AboveGround() then
		canDoubleJump = true
	else
		if jumpPressed and canDoubleJump then
			canDoubleJump = false
			rootPart.AssemblyLinearVelocity = Vector3.new(0, Config.DoubleJumpPower, 0)
		end
	end
end

local camera = workspace.CurrentCamera

-- Remote Listeners
Remotes.UpdateTimer.OnClientEvent:Connect(function(time)
	timeLeft = time
end)

Remotes.PlayerDied.OnClientEvent:Connect(function(lifeCount)
	lives = lifeCount
end)

Remotes.GameComplete.OnClientEvent:Connect(function()
	-- Show completion UI
	print("Level Complete!")
end)

-- Loop
RunService.RenderStepped:Connect(function(dt)
	UpdateMovement(dt)
end)

-- Input Connections
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	if input.KeyCode == Enum.KeyCode.Space then
		jumpPressed = true
	end
end)

UserInputService.InputEnded:Connect(function(input, processed)
	if processed then return end
	if input.KeyCode == Enum.KeyCode.Space then
		jumpPressed = false
	end
end)

print("Client Controller Ready.")