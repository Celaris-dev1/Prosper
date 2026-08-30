--!strict
-- GameOver.lua
-- Game over screen with final score and restart button.

local GameOver = {}
GameOver.__index = GameOver

function GameOver.new(parent: Instance)
	local self = setmetatable({}, GameOver)

	self.parent = parent
	self.frame = Instance.new("Frame")
	self.frame.Name = "GameOver"
	self.frame.Size = UDim2.new(1, 0, 1, 0)
	self.frame.BackgroundColor3 = Color3.new(0.1, 0.1, 0.1)
	self.frame.BackgroundTransparency = 0.5
	self.frame.Visible = false
	self.frame.Parent = parent

	-- Game over title
	local title = Instance.new("TextLabel")
	title.Name = "Title"
	title.Size = UDim2.new(0, 400, 0, 80)
	title.Position = UDim2.new(0.5, -200, 0.3, -40)
	title.BackgroundTransparency = 1
	title.Text = "Game Over"
	title.TextSize = 48
	title.TextColor3 = Color3.new(1, 0.2, 0.2)
	title.Font = Enum.Font.GothamBlack
	title.Parent = self.frame

	-- Final score label
	self.scoreLabel = Instance.new("TextLabel")
	self.scoreLabel.Name = "ScoreLabel"
	self.scoreLabel.Size = UDim2.new(0, 300, 0, 50)
	self.scoreLabel.Position = UDim2.new(0.5, -150, 0.45, -25)
	self.scoreLabel.BackgroundTransparency = 1
	self.scoreLabel.Text = "Final Score: 0"
	self.scoreLabel.TextSize = 28
	self.scoreLabel.TextColor3 = Color3.new(1, 1, 1)
	self.scoreLabel.Font = Enum.Font.GothamBold
	self.scoreLabel.Parent = self.frame

	-- Restart button
	self.restartButton = Instance.new("TextButton")
	self.restartButton.Name = "RestartButton"
	self.restartButton.Size = UDim2.new(0, 200, 0, 60)
	self.restartButton.Position = UDim2.new(0.5, -100, 0.6, -30)
	self.restartButton.BackgroundColor3 = Color3.new(0.2, 0.6, 1)
	self.restartButton.Text = "Restart"
	self.restartButton.TextSize = 24
	self.restartButton.TextColor3 = Color3.new(1, 1, 1)
	self.restartButton.Font = Enum.Font.GothamBold
	self.restartButton.Parent = self.frame

	self.restartButton.Activated:Connect(function()
		if self.onRestart then
			self.onRestart()
		end
	end)

	return self
end

function GameOver:show(finalScore: number)
	if type(finalScore) == "number" then
		self.scoreLabel.Text = `Final Score: {finalScore}`
	end
	self.frame.Visible = true
end

function GameOver:hide()
	self.frame.Visible = false
end

return GameOver