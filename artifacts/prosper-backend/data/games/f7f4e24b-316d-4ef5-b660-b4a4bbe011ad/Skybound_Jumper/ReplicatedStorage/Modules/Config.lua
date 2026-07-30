--[=[
	@type Config {
		JumpPower: number,
		DoubleJumpPower: number,
		DashSpeed: number,
		DashCooldown: number,
		Gravity: number,
		CollectibleValue: number,
		CheckpointReward: number,
	}
]=]

local Config = {
	JumpPower = 50,
	DoubleJumpPower = 40,
	DashSpeed = 100,
	DashCooldown = 2, -- seconds
	Gravity = 196.2,
	CollectibleValue = 10,
	CheckpointReward = 50,
}

return Config