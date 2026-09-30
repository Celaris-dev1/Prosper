local Damage = import("Shared.Logic.Damage")
local Config = import("Shared.Config")

return {
	["a hit lowers hp and kills at zero"] = function()
		local hp, dead = Damage.applyHit(2)
		check.eq(hp, 2 - Config.BOLT_DAMAGE)
		check.eq(dead, false)
		local hp2, dead2 = Damage.applyHit(1)
		check.eq(hp2, 0)
		check.eq(dead2, true)
	end,

	["overkill never goes below zero"] = function()
		local hp, dead = Damage.applyHit(1, 99)
		check.eq(hp, 0)
		check.eq(dead, true)
	end,

	["contact hurts at most once per cooldown"] = function()
		check.eq(Damage.canContactHurt(10, 10), false)
		check.eq(Damage.canContactHurt(10 + Config.CONTACT_COOLDOWN + 0.001, 10), true) -- a hair past: floats make the exact boundary unreliable
		check.eq(Damage.canContactHurt(0, -math.huge), true)
	end,

	["contact uses the contact radius"] = function()
		local r = Config.DRONE_CONTACT_RADIUS
		check.eq(Damage.inContact(r - 0.1, 0, 0), true)
		check.eq(Damage.inContact(r + 0.1, 0, 0), false)
		check.eq(Damage.inContact(0, r - 0.1, 0), true)
	end,
}
