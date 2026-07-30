--[=[
	@class LocalMain
	Client-side control logic for character movement and interaction.
]=]

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlatformerEvents = require(ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local LocalPlayer = Players.LocalPlayer
local Character = LocalPlayer.Character or LocalPlayer.CharacterAdded:Wait()
local Humanoid = Character:WaitForChild("Humanoid")
local RootPart = Character:WaitForChild("HumanoidRootPart")

-- State Variables
local CanJump = true
local JumpCount = 0
local IsDashing = false
local LastDashTime = 0
local Grounded = false

-- Input Handling
local JumpPressed = false
local DashPressed = false

local function UpdateGroundedStatus()
	-- Simple raycast down to detect ground
	local rayOrigin = RootPart.Position + Vector3.new(0, 1, 0)
	local rayDirection = Vector3.new(0, -1, 0)
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = {Character}
	params.FilterType = Enum.RaycastFilterType.Exclude
	
	local result = workspace:Raycast(rayOrigin, rayDirection, params)
	Grounded = result ~= nil
end

local function HandleJump()
	if Grounded then
		JumpCount = 1
		Humanoid.Jump = true
	elseif JumpCount < 2 then
		JumpCount += 1
		Humanoid.Jump = true
		-- Apply extra force for double jump
		RootPart.Velocity = Vector3.new(RootPart.Velocity.X, Config.DoubleJumpPower, RootPart.Velocity.Z)
	end
end

local function HandleDash()
	local now = tick()
	if now - LastDashTime >= Config.DashCooldown then
		LastDashTime = now
		
		-- Send request to server
		local event = PlatformerEvents.Get("RequestDash")
		if event then
			event:FireServer(nil)
		end
		
		-- Visual feedback / Physics impulse
		IsDashing = true
		RootPart.Velocity = Vector3.new(RootPart.Velocity.X, 0, RootPart.Velocity.Z) + 
			Vector3.new(0, 0, 1) * Config.DashSpeed * Humanoid.MoveDirection.Unit
		task.delay(Config.DashCooldown, function()
			IsDashing = false
		end)
	end
end

UserInputService.InputBegan:Connect(function(input, gameProcessed)
	if gameProcessed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		HandleJump()
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		HandleDash()
	end
end)

-- Heartbeat Loop
RunService.RenderStepped:Connect(function()
	UpdateGroundedStatus()
end)

-- Listen for Server Updates
local updateEvent = PlatformerEvents.Get("UpdateGameState")
if updateEvent then
	updateEvent.OnClientEvent:Connect(function(data)
		if data.Type == "Collectible" then
			-- Update UI locally
			print("Collectible Updated:", data.Value)
		elseif data.Type == "Checkpoint" then
			print("Checkpoint Reached:", data.Name)
		end
	end)
end

-- Cleanup
LocalPlayer.CharacterAdded:Connect(function(newChar)
	Character = newChar
	Humanoid = Character:WaitForChild("Humanoid")
	RootPart = Character:WaitForChild("HumanoidRootPart")
end)