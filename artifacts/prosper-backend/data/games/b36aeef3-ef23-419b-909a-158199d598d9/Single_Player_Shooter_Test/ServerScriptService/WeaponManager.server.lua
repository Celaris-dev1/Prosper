--[=[
	@module WeaponManager
	@description Server-side hit registration and damage application.
]=]

local Workspace = game:GetService("Workspace")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage.Remotes.GameEvents)
local Config = require(ReplicatedStorage.Modules.Config)
local GameManager = require(script.Parent.GameManager)

Remotes.Shoot.OnServerEvent:Connect(function(player, position, direction)
	if not GameManager.State.IsRunning then return end
	
	local rayParams = RaycastParams.new()
	rayParams.FilterDescendantsInstances = {Workspace}
	rayParams.FilterType = Enum.RaycastFilterType.Exclude
	rayParams.IgnoreWater = true
	
	local origin = player.Camera.CFrame.Position
	local rayDirection = player.Camera.CFrame.LookVector * 1000
	
	local result = Workspace:Raycast(origin, rayDirection, rayParams)
	
	if result and result.Instance then
		local human = result.Instance:FindFirstChildOfClass("Humanoid")
		if human then
			-- Check if enemy
			local enemyData = nil
			for _, edata in pairs(GameManager.State.ActiveEnemies) do
				if edata.Model:FindFirstChild("Head") == result.Instance or edata.Model:FindFirstChild("HumanoidRootPart") == result.Instance then
					enemyData = edata
					break
				end
			end
			
			if enemyData then
				enemyData.Health -= Config.Player.WeaponDamage
				Remotes.Damage:FireClient(player, result.Position, true)
				
				if enemyData.Health <= 0 then
					enemyData.Model:Destroy()
					GameManager.State.ActiveEnemies[result.Instance:GetObjectId()] = nil
					
					-- Reward
					local data = require(script.Parent.DataManager).GetCachedData(player.UserId)
					if data then
						data.Score += Config.Score.KillReward
						data.Kills += 1
					end
				end
			end
		end
	end
end)

return {
	RegisterHit = Remotes.Shoot,
}