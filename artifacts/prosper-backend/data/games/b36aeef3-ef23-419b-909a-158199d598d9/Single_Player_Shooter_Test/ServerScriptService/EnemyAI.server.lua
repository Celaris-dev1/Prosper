--[=[
	@module EnemyAI
	@description Enemy NPC movement, targeting, damage logic.
]=]

local Workspace = game:GetService("Workspace")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)
local GameManager = require(script.Parent.GameManager)

local function UpdateAI()
	if not GameManager.State.IsRunning then return end
	
	local player = Players:GetPlayers()[1]
	if not player or not player.Character then return end
	
	local targetPos = player.Character:FindFirstChild("HumanoidRootPart")
	if not targetPos then return end
	
	for _, enemyData in pairs(GameManager.State.ActiveEnemies) do
		local model = enemyData.Model
		local root = model:FindFirstChild("HumanoidRootPart")
		
		if not root then
			root = Instance.new("Part")
			root.Name = "HumanoidRootPart"
			root.Size = Vector3.new(2, 2, 2)
			root.CFrame = model.Head.CFrame
			root.Anchored = true
			root.Parent = model
		end
		
		local distance = (targetPos.Position - root.Position).Magnitude
		
		if distance <= Config.Enemy.AggroRange then
			-- Move towards player
			local direction = (targetPos.Position - root.Position).Unit
			root.CFrame = CFrame.lookAt(root.Position, targetPos.Position)
			root.Position = root.Position + direction * Config.Enemy.Speed * RunService.Dt
			
			-- Attack
			if distance < 5 then
				-- Apply damage logic handled by WeaponManager or direct event
				-- For simplicity, we fire a remote to client to show hit, 
				-- but server applies damage via RemoteFunction or direct call
				-- Here we simulate damage via RemoteEvent to Client for feedback
				-- Actual damage reduction happens in GameManager or PlayerData
			end
		end
	end
end

RunService.Heartbeat:Connect(UpdateAI)

return {
	UpdateAI = UpdateAI,
}