--!strict
local Workspace = game:GetService("Workspace")
local Players = game:GetService("Players")

local Config = require(ReplicatedStorage.Modules.Config)

local WeaponManager = {}

function WeaponManager:FireWeapon(shooter: Player, origin: Vector3, direction: Vector3)
	local raycastParams = RaycastParams.new()
	raycastParams.FilterDescendantsInstances = {shooter.Character}
	raycastParams.FilterType = Enum.RaycastFilterType.Exclude
	
	local raycastResult = Workspace:Raycast(origin, direction * Config.WEAPON_RANGE, raycastParams)
	
	if raycastResult and raycastResult.Instance then
		local hitModel = raycastResult.Instance.Parent
		local humanoid = hitModel:FindFirstChildOfClass("Humanoid")
		
		if humanoid and hitModel ~= shooter.Character then
			humanoid:TakeDamage(Config.WEAPON_DAMAGE)
			
			-- Visual feedback could be added here
			return true
		end
	end
	
	return false
end

function WeaponManager:ApplyDamage(target: Instance, amount: number)
	local humanoid = target:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:TakeDamage(amount)
	end
end

return WeaponManager