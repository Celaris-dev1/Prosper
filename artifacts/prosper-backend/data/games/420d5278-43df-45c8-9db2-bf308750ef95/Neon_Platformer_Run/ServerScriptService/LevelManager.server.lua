--[=[
	@module LevelManager
	Manages level state, checkpoints, and validates client actions.
]=]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local PlatformerEvents = require(script.Parent.Parent.ReplicatedStorage.Remotes.PlatformerEvents)
local DataManager = require(script.Parent.DataManager)

type GameState = {
	CurrentLevel: number,
	ActiveCheckpoints: {number},
	IsLevelActive: boolean
}

local GameState: GameState = {
	CurrentLevel = 1,
	ActiveCheckpoints = {},
	IsLevelActive = true
}

local function ValidateJump(player: Player, force: number?)
	local humanoid = player.Character and player.Character:FindFirstChildWhichIsA("Humanoid")
	if not humanoid then return false end
	
	if force and force < 10 then return false end
	humanoid.JumpPower = 50
	humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
	return true
end

local function ValidateDash(player: Player, direction: Vector3?)
	if not direction then return false end
	-- Simple validation: ensure direction is valid vector
	if direction.Magnitude < 1 then return false end
	return true
end

local function ValidateCollectible(player: Player, itemTag: string)
	-- Verify item exists in workspace
	local item = workspace:FindFirstChild(itemTag)
	if not item then return false end
	if item:IsA("Model") or item:IsA("Part") then
		item:Destroy()
		return true
	end
	return false
end

local function ResetPlayer(player: Player)
	local char = player.Character
	if char then
		char:BreakJoints()
		char:Destroy()
	end
end

Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function(char)
		char:WaitForChild("Humanoid")
		-- Spawn at first checkpoint
		local startPos = workspace:FindFirstChild("StartPoint")
		if startPos then
			char:SetPrimaryPartCFrame(startPos.CFrame)
		end
	end)
end)

-- Remote Event Handlers
PlatformerEvents.Get("Jump").OnServerEvent:Connect(function(player)
	ValidateJump(player)
end)

PlatformerEvents.Get("Dash").OnServerEvent:Connect(function(player, direction)
	if ValidateDash(player, direction) then
		-- Trigger server-side dash effect or velocity change
		local char = player.Character
		if char then
			local root = char:FindFirstChild("HumanoidRootPart")
			if root then
				root.AssemblyLinearVelocity = direction * 40
			end
		end
	end
end)

PlatformerEvents.Get("CollectItem").OnServerEvent:Connect(function(player, itemId)
	if ValidateCollectible(player, itemId) then
		local data = DataManager.LoadData(player)
		data.Collectibles += Config.Gameplay.CollectibleValue
		player:SetAttribute("NeonData", data)
		PlatformerEvents.FireClient(player, "UpdateScore", data.Collectibles)
		DataManager.QueueSave(player)
	end
end)

PlatformerEvents.Get("LevelComplete").OnServerEvent:Connect(function(player)
	local data = DataManager.LoadData(player)
	data.Level += 1
	player:SetAttribute("NeonData", data)
	PlatformerEvents.FireClient(player, "LevelUp", data.Level)
	DataManager.QueueSave(player)
end)

PlatformerEvents.Get("PlayerDeath").OnServerEvent:Connect(function(player)
	local data = DataManager.LoadData(player)
	data.Deaths += 1
	player:SetAttribute("NeonData", data)
	
	ResetPlayer(player)
	-- Respawn at last checkpoint logic would go here
end)

return GameState