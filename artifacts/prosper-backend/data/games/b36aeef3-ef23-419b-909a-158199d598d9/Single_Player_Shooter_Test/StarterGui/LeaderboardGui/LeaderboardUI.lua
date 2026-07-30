--[=[
	@module LeaderboardUI
	@description Top scores display panel (Bottom Right).
]=]

local Players = game:GetService("Players")
local StarterGui = game:GetService("StarterGui")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local LeaderboardManager = require(script.Parent.Parent.Parent.ServerScriptService.LeaderboardManager.server)

local screenGui = StarterGui:WaitForChild("ShooterHUD")

local leaderboardFrame = Instance.new("Frame")
leaderboardFrame.Name = "LeaderboardFrame"
leaderboardFrame.Size = UDim2.new(0, 250, 0, 300)
leaderboardFrame.Position = UDim2.new(1, -260, 1, -310)
leaderboardFrame.BackgroundColor3 = Config.UI.SurfaceColor
leaderboardFrame.BorderSizePixel = 0
leaderboardFrame.Parent = screenGui

local title = Instance.new("TextLabel")
title.Name = "Title"
title.Size = UDim2.new(1, 0, 0, 40)
title.BackgroundTransparency = 1
title.Text = "Top Scores"
title.TextColor3 = Config.UI.PrimaryColor
title.TextSize = Config.UI.FontSizeTitle
title.Font = Config.UI.Font
title.Parent = leaderboardFrame

local scrollFrame = Instance.new("ScrollingFrame")
scrollFrame.Name = "ScrollFrame"
scrollFrame.Size = UDim2.new(1, -20, 1, -50)
scrollFrame.Position = UDim2.new(0, 10, 0, 50)
scrollFrame.BackgroundTransparency = 1
scrollFrame.ScrollBarThickness = 4
scrollFrame.CanvasSize = UDim2.new(0, 0, 0, 0)
scrollFrame.Parent = leaderboardFrame

local templateLabel = Instance.new("TextLabel")
templateLabel.Name = "Template"
templateLabel.Size = UDim2.new(1, 0, 0, 30)
templateLabel.BackgroundTransparency = 1
templateLabel.TextColor3 = Config.UI.TextPrimary
templateLabel.TextSize = Config.UI.FontSizeHud
templateLabel.Font = Config.UI.Font
templateLabel.TextXAlignment = Enum.TextXAlignment.Left
templateLabel.Visible = false
templateLabel.Parent = scrollFrame

local function UpdateLeaderboard()
	local scores = LeaderboardManager.GetTopScores(10)
	
	for _, label in ipairs(scrollFrame:GetChildren()) do
		if label:IsA("TextLabel") and label ~= templateLabel then
			label:Destroy()
		end
	end
	
	scrollFrame.CanvasSize = UDim2.new(0, 0, 0, #scores * 30)
	
	for i, entry in ipairs(scores) do
		local label = templateLabel:Clone()
		label.Name = "Score_" .. i
		label.Text = i .. ". " .. entry.UserId .. ": " .. entry.Score
		label.Position = UDim2.new(0, 0, 0, (i - 1) * 30)
		label.Visible = true
		label.Parent = scrollFrame
	end
end

-- Refresh every 10 seconds
while true do
	task.wait(10)
	UpdateLeaderboard()
end

print("LeaderboardUI Initialized")