--!strict
-- The server never trusts a fire request. It checks the payload's shape, normalises the direction,
-- and enforces the cooldown. Pure, so exploits are covered by unit tests.
local Config = require(script.Parent.Parent.Config)

local FireValidator = {}

export type FireState = { lastFire: number }
export type Result = { ok: boolean, reason: string?, dx: number?, dz: number? }

local function finite(n: any): boolean
	return type(n) == "number" and n == n and n ~= math.huge and n ~= -math.huge
end

function FireValidator.newState(): FireState
	return { lastFire = -math.huge }
end

function FireValidator.validate(payload: any, state: FireState, now: number): Result
	if type(payload) ~= "table" then
		return { ok = false, reason = "payload must be a table" }
	end
	local dx, dz = payload.dx, payload.dz
	if not finite(dx) or not finite(dz) then
		return { ok = false, reason = "dx and dz must be finite numbers" }
	end
	local length = math.sqrt(dx * dx + dz * dz)
	if length < 1e-4 then
		return { ok = false, reason = "direction is zero" }
	end
	if now - state.lastFire < Config.FIRE_COOLDOWN then
		return { ok = false, reason = "cooldown" }
	end
	state.lastFire = now
	return { ok = true, dx = dx / length, dz = dz / length }
end

return FireValidator
