local WeaponManager = {}
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)

local ProjectilePool = {}

function WeaponManager.FireProjectile(source, target, isBoss)
	local projectile = Instance.new("Part")
	projectile.Shape = Enum.PartType.Ball
	projective.Size = Vector3.new(0.5, 0.5, 0.5)
	projectile.Color = isBoss and Config.COLORS.bossBullet or Config.COLORS.playerBullet
	projectile.Anchored = true
	projectile.CanCollide = true
	projectile.Transparency = 0.5
	projectile.Parent = workspace
	
	local velocity = (target.CFrame.Position - source.CFrame.Position).Unit * (isBoss and Config.BOSS_BULLET_SPEED or Config.PLAYER_BULLET_SPEED)
	
	task.spawn(function()
		local startTime = tick()
		while true do
			local elapsed = tick() - startTime
			if elapsed > 5 then break end -- Despawn after 5s
			
			local currentPos = source.CFrame.Position + velocity * elapsed
			projectile.CFrame = CFrame.new(currentPos)
			
			-- Simple collision detection
			local hitParts = workspace:GetPartBoundsInBox(projectile.CFrame, Vector3.new(1,1,1))
			for _, part in ipairs(hitParts) do
				if part ~= projectile and part.Parent ~= workspace then
					local parent = part.Parent
					if parent:FindFirstChild("Humanoid") then
						parent.Humanoid:TakeDamage(isBoss and Config.BOSS_DAMAGE or Config.PLAYER_DAMAGE)
						projectile:Destroy()
						break
					end
				end
			end
			
			task.wait(0.1)
		end
		projectile:Destroy()
	end)
end

return WeaponManager