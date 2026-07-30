--!strict
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local CombatEvents = Remotes:WaitForChild("RPGEvents"):WaitForChild("Combat")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera

local function shoot(target: Vector3)
	CombatEvents.Fire:FireServer({
		TargetId = target,
		Damage = 10,
		Type = "Kinetic"
	})
end

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	if input.KeyCode == Enum.KeyCode.MouseButton1 then
		shoot(camera.CFrame.Position)
	end
end)

print("LocalMain client loaded.")