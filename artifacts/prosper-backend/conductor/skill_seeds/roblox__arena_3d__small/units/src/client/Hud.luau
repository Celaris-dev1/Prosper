--!strict
-- The heads-up display: score, wave, health and the status banner. Pure presentation.
local Players = game:GetService("Players")

local Hud = {}

local function label(parent: Instance, name: string, position: UDim2, size: UDim2, text: string): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = name
	l.BackgroundTransparency = 1
	l.Position = position
	l.Size = size
	l.Font = Enum.Font.GothamBold
	l.TextSize = 22
	l.TextColor3 = Color3.fromRGB(225, 240, 255)
	l.TextStrokeColor3 = Color3.fromRGB(40, 120, 255)
	l.TextStrokeTransparency = 0.4
	l.Text = text
	l.Parent = parent
	return l
end

export type Hud = { update: (state: any) -> (), setHealth: (fraction: number) -> () }

function Hud.create(): Hud
	local gui = Instance.new("ScreenGui")
	gui.Name = "IonHud"
	gui.ResetOnSpawn = false
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	local score = label(gui, "Score", UDim2.fromOffset(16, 12), UDim2.fromOffset(240, 30), "SCORE 0")
	score.TextXAlignment = Enum.TextXAlignment.Left
	local waveLabel = label(gui, "Wave", UDim2.new(1, -256, 0, 12), UDim2.fromOffset(240, 30), "WAVE 0")
	waveLabel.TextXAlignment = Enum.TextXAlignment.Right
	local banner = label(gui, "Banner", UDim2.fromScale(0.5, 0.35), UDim2.fromOffset(0, 0), "")
	banner.AnchorPoint = Vector2.new(0.5, 0.5)
	banner.TextSize = 54
	banner.TextColor3 = Color3.fromRGB(40, 230, 255)

	local barBack = Instance.new("Frame")
	barBack.Name = "HealthBack"
	barBack.AnchorPoint = Vector2.new(0.5, 0)
	barBack.Position = UDim2.new(0.5, 0, 0, 16)
	barBack.Size = UDim2.fromOffset(260, 14)
	barBack.BackgroundColor3 = Color3.fromRGB(10, 14, 40)
	barBack.Parent = gui
	local bar = Instance.new("Frame")
	bar.Name = "Health"
	bar.Size = UDim2.fromScale(1, 1)
	bar.BackgroundColor3 = Color3.fromRGB(40, 230, 255)
	bar.Parent = barBack

	local hud = {} :: Hud
	function hud.update(state: any)
		if type(state) ~= "table" then
			return
		end
		local mine = Players.LocalPlayer:FindFirstChild("leaderstats")
		local value = mine and mine:FindFirstChild("Score")
		score.Text = "SCORE " .. tostring(if value and value:IsA("IntValue") then value.Value else 0)
		waveLabel.Text = "WAVE " .. tostring(state.wave or 0)
		banner.Text = if state.status == "won" then "ARENA CLEARED" elseif state.status == "intermission" then "NEXT WAVE" else ""
	end
	function hud.setHealth(fraction: number)
		local f = math.clamp(fraction, 0, 1)
		bar.Size = UDim2.fromScale(f, 1)
		bar.BackgroundColor3 = Color3.fromRGB(40, 230, 255):Lerp(Color3.fromRGB(255, 64, 76), 1 - f)
	end
	return hud
end

return Hud
