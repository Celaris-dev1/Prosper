--!strict
--[[
	Client-Side Control Logic
	Handles Input, Movement Prediction, and Remote Communication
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

-- Input Handling
local jumpPressed = false
local dashPressed = false

UserInputService.InputBegan:Connect(function(input, gameProcessed)
	if gameProcessed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		jumpPressed = true
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		dashPressed = true
	end
end)

UserInputService.InputEnded:Connect(function(input, gameProcessed)
	if gameProcessed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		jumpPressed = false
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		dashPressed = false
	end
end)

-- Movement Loop
RunService.RenderStepped:Connect(function(dt)
	if not character or not humanoid then return end
	
	-- Dash Cooldown Tick
	if isDashing then
		dashCooldown -= dt
		if dashCooldown <= 0 then
			isDashing = false
		end
	end
	
	-- Jump Logic
	if jumpPressed and humanoid.FloorMaterial ~= Enum.Material.Air then
		humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
		Remotes.JumpRequest:FireServer()
		canDoubleJump = true
		jumpPressed = false
	elseif jumpPressed and canDoubleJump and humanoid.FloorMaterial == Enum.Material.Air then
		-- Double Jump
		humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
		rootPart.Velocity = Vector3.new(rootPart.Velocity.X, Config.DoubleJumpPower, rootPart.Velocity.Z)
		canDoubleJump = false
		jumpPressed = false
	end
	
	-- Dash Logic
	if dashPressed and not isDashing and dashCooldown <= 0 then
		isDashing = true
		dashCooldown = Config.DashCooldown
		Remotes.DashRequest:FireServer()
		
		-- Apply Dash Force
		local direction = humanoid.MoveDirection.Magnitude > 0 
			and humanoid.MoveDirection 
			else Vector3.new(0, 0, 1)
		direction = direction.Unit
		
		rootPart.Velocity = Vector3.new(direction.X * Config.DashForce, rootPart.Velocity.Y, direction.Z * Config.DashForce)
		dashPressed = false
	end
end)

-- Health Sync (Simulated via Remote for demo)
Remotes.PlayerDeath.OnClientEvent:Connect(function()
	-- Trigger local death animation or effect
	humanoid.Health = 0
end)

Remotes.Respawn.OnClientEvent:Connect(function()
	character = player.Character or player.CharacterAdded:Wait()
	humanoid = character:WaitForChild("Humanoid")
	rootPart = character:WaitForChild("HumanoidRootPart")
end)

print("Jumping Frenzy Client Loaded")