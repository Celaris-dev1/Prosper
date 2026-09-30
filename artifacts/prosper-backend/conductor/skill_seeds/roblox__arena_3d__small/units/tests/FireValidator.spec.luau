local FireValidator = import("Shared.Logic.FireValidator")
local Config = import("Shared.Config")

return {
	["a good request is accepted and the direction is normalised"] = function()
		local state = FireValidator.newState()
		local r = FireValidator.validate({ dx = 3, dz = 4 }, state, 10)
		check.eq(r.ok, true)
		check.near(r.dx, 0.6, 1e-9)
		check.near(r.dz, 0.8, 1e-9)
	end,

	["exploit payloads are rejected"] = function()
		local state = FireValidator.newState()
		for _, bad in { "x", 5, true, {}, { dx = "1", dz = 0 }, { dx = 0, dz = 0 }, { dx = 0 / 0, dz = 1 }, { dx = math.huge, dz = 1 }, { dx = 1 } } do
			check.eq(FireValidator.validate(bad, state, 100).ok, false, "rejects " .. tostring(bad))
		end
	end,

	["the cooldown is enforced and resets after it passes"] = function()
		local state = FireValidator.newState()
		check.eq(FireValidator.validate({ dx = 1, dz = 0 }, state, 50).ok, true)
		check.eq(FireValidator.validate({ dx = 1, dz = 0 }, state, 50 + Config.FIRE_COOLDOWN / 2).ok, false)
		check.eq(FireValidator.validate({ dx = 1, dz = 0 }, state, 50 + Config.FIRE_COOLDOWN + 0.01).ok, true)
	end,

	["a rejected request does not start the cooldown"] = function()
		local state = FireValidator.newState()
		FireValidator.validate({ dx = 0, dz = 0 }, state, 10)
		check.eq(FireValidator.validate({ dx = 1, dz = 0 }, state, 10.01).ok, true)
	end,
}
