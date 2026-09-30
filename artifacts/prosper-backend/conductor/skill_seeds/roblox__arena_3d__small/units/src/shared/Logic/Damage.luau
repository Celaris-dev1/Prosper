--!strict
-- Hit and contact rules.
local Config = require(script.Parent.Parent.Config)

local Damage = {}

-- Returns the new hit points and whether the target died.
function Damage.applyHit(hp: number, amount: number?): (number, boolean)
	local left = hp - (amount or Config.BOLT_DAMAGE)
	if left <= 0 then
		return 0, true
	end
	return left, false
end

-- A drone touching a player hurts at most once per CONTACT_COOLDOWN.
function Damage.canContactHurt(now: number, lastHurt: number): boolean
	return now - lastHurt >= Config.CONTACT_COOLDOWN
end

function Damage.inContact(dx: number, dy: number, dz: number): boolean
	return math.sqrt(dx * dx + dy * dy + dz * dz) <= Config.DRONE_CONTACT_RADIUS
end

return Damage
