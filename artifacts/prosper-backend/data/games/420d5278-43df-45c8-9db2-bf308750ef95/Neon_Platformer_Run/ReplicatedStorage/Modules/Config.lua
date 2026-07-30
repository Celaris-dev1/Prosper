--[=[
	@type Config {
		Physics: {
			JumpPower: number,
			DoubleJumpPower: number,
			DashSpeed: number,
			GroundFriction: number,
			AirControl: number
		},
		UI: {
			Primary: Color3,
			Secondary: Color3,
			Background: Color3,
			Surface: Color3,
			Text: Color3,
			TextMuted: Color3,
			Danger: Color3,
			Success: Color3,
			HudBg: Color3,
			HudText: Color3,
			FontPrimary: string,
			FontMono: string,
			FontSizeHud: number,
			FontSizeTitle: number
		},
		Gameplay: {
			LivesPerLevel: number,
			CollectibleValue: number,
			CheckpointDistance: number
		}
	}
]=]

local Config = {}

-- Physics Configuration
Config.Physics = {
	JumpPower = 50,
	DoubleJumpPower = 45,
	DashSpeed = 40,
	GroundFriction = 10,
	AirControl = 0.5,
	FallSpeed = 196
}

-- UI Palette Configuration (Neon Aesthetic)
Config.UI = {
	Primary = Color3.fromHex("#08F7FE"),
	Secondary = Color3.fromHex("#FE53BB"),
	Background = Color3.fromHex("#141414"),
	Surface = Color3.fromHex("#333333"),
	Text = Color3.fromHex("#FFFFFF"),
	TextMuted = Color3.fromHex("#AAAAAA"),
	Danger = Color3.fromHex("#FF0033"),
	Success = Color3.fromHex("#00FF44"),
	HudBg = Color3.fromHex("#00000088"),
	HudText = Color3.fromHex("#FFFFFF"),
	FontPrimary = "Arial",
	FontMono = "JetBrains Mono",
	FontSizeHud = 18,
	FontSizeTitle = 36
}

-- Gameplay Configuration
Config.Gameplay = {
	LivesPerLevel = 3,
	CollectibleValue = 10,
	CheckpointDistance = 50
}

return Config