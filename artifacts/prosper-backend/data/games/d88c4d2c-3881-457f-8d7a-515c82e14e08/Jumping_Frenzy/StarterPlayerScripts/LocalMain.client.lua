--!strict
--[[
	LocalMain.client.lua
	Client entry point for input handling and game logic.
]]

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local Events = require(ReplicatedStorage.Remotes.PlatformerEvents)

local LocalPlayer = Players.LocalPlayer
local Character = nil
local Humanoid = nil
local RootPart = nil

-- State
local CanJump = true
local DoubleJumpAvailable = true
local IsDashing = false

-- Initialize HUD
local function InitHUD()
	local HUDModule = require(script.Parent.Parent.StarterGui.HUD.PlatformerHUD)
	HUDModule.Create(LocalPlayer)
end

-- Input Handling
local function OnTouchBegan(input: InputObject, gameProcessed: boolean)
	if gameProcessed then return end
	if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
		Jump()
	end
end

local function OnTouchEnded(input: InputObject, gameProcessed: boolean)
	if gameProcessed then return end
	if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
		StopJump()
	end
end

local function Jump()
	if CanJump and Humanoid then
		Humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
		CanJump = false
		DoubleJumpAvailable = true
	end
end

local function StopJump()
	CanJump = true
end

local function DoubleJump()
	if DoubleJumpAvailable and Humanoid then
		-- Simulate jump force manually for double jump feel
		local root = RootPart
		if root then
			root.AssemblyLinearVelocity = Vector3.new(0, Config.DoubleJumpPower, 0)
		end
		DoubleJumpAvailable = false
	end
end

local function Dash()
	if not IsDashing and Humanoid then
		IsDashing = true
		local direction = Humanoid.MoveDirection.Unit
		if direction.Magnitude > 0 then
			RootPart.AssemblyLinearVelocity = direction * Config.DashSpeed
		end
		task.delay(0.5, function()
			IsDashing = false
		end)
	end
end

-- Character Setup
local function OnCharacterAdded(character: Model)
	Character = character
	Humanoid = character:WaitForChild("Humanoid")
	RootPart = character:WaitForChild("HumanoidRootPart")
	
	-- Enable Double Jump via Mouse/Touch
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then return end
		if input.KeyCode == Enum.KeyCode.Space then
			Jump()
		elseif input.KeyCode == Enum.KeyCode.LeftShift then
			Dash()
		end
	end)
	
	UserInputService.InputEnded:Connect(function(input, processed)
		if processed then return end
		if input.KeyCode == Enum.KeyCode.Space then
			StopJump()
		end
	end)
	
	-- Touch support for mobile
	UserInputService.TouchEnded:Connect(OnTouchEnded)
	UserInputService.TouchBegan:Connect(OnTouchBegan)
	
	-- Auto Jump on Spacebar press
	RunService.RenderStepped:Connect(function()
		if Humanoid and Humanoid.FloorMaterial ~= Enum.Material.Air then
			CanJump = true
		end
	end)
end

-- Initial Setup
LocalPlayer.CharacterAdded:Connect(OnCharacterAdded)
if LocalPlayer.Character then
	OnCharacterAdded(LocalPlayer.Character)
end

-- Initialize UI
InitHUD()

print("Jumping Frenzy Client Initialized")