--!strict
-- Client: shows the HUD and turns input into a direction. It never decides a hit or a score.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Remotes = require(Shared.Remotes)
local Hud = require(script.Hud)

local hud = Hud.create()
Remotes.State.OnClientEvent:Connect(function(state: any)
	hud.update(state)
end)

local function watchHealth(character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	hud.setHealth(humanoid.Health / humanoid.MaxHealth)
	humanoid.HealthChanged:Connect(function(health)
		hud.setHealth(health / humanoid.MaxHealth)
	end)
end
local localPlayer = Players.LocalPlayer
if localPlayer.Character then
	watchHealth(localPlayer.Character)
end
localPlayer.CharacterAdded:Connect(watchHealth)

local lastSent = 0
local function fire()
	local now = os.clock()
	if now - lastSent < Config.FIRE_COOLDOWN then
		return
	end
	lastSent = now
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	local look = camera.CFrame.LookVector
	Remotes.Fire:FireServer({ dx = look.X, dz = look.Z })
end

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.KeyCode == Enum.KeyCode.Space or input.UserInputType == Enum.UserInputType.MouseButton1 then
		fire()
	end
end)
