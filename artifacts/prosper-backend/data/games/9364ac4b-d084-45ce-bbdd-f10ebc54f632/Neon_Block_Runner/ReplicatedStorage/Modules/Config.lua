--!strict
-- Configuration Constants for Neon Block Runner

return {
	Physics = {
		JumpPower = 50,
		DoubleJumpPower = 40,
		GroundFriction = 10,
		AirControl = 0.5,
		GravityScale = 1,
	},
	Gameplay = {
		CoinValue = 10,
		MaxLives = 3,
		CheckpointDistance = 50,
		RespawnDelay = 2,
	},
	UI = {
		HUDFont = "Arial",
		HUDFontSize = 18,
		TitleFontSize = 36,
		Palette = {
			Primary = Color3.fromHex("#33CCFF"),
			Secondary = Color3.fromHex("#FF99CC"),
			Background = Color3.fromHex("#2F4F7F"),
			Surface = Color3.fromHex("#6495ED"),
			Text = Color3.fromHex("#FFFFFF"),
			TextMuted = Color3.fromHex("#AAAAAA"),
			Danger = Color3.fromHex("#FF3737"),
			Success = Color3.fromHex("#33CC33"),
			HUD_BG = Color3.fromHex("#00000088"),
			HUD_Text = Color3.fromHex("#CCCCCC"),
		},
	},
}