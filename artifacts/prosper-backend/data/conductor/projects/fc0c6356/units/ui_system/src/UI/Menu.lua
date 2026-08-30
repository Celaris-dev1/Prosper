--!strict
-- Menu.lua
-- Main menu with a start button.

local Menu = {}
Menu.__index = Menu

function Menu.new(parent: Instance)
	local self = setmetatable({}, Menu)

	self.parent = parent
	self.frame = Instance.new("Frame")
	self.frame.Name = "Menu"
	self.frame.Size = UDim2.new(1, 0, 1, 0)
	self.frame.BackgroundColor3 = Color3.new(0.1, 0.1, 0.1)
	self.frame.BackgroundTransparency = 0.5
	self.frame.Visible = false
	self.frame.Parent = parent

	-- Title
	local title = Instance.new("TextLabel")
	title.Name = "Title"
	title.Size = UDim2.new(0, 600, 0, 100)
	title.Position = UDim2.new(0.5, -300, 0.2, -50)
	title.BackgroundTransparency = 1
	title.Text = "Sky Colony Defense"
	title.TextSize = 48
	title.TextColor3 = Color3.new(1, 1, 1)
	title.Font = Enum.Font.GothamBlack
	title.Parent = self.frame

	-- Start button
	self.startButton = Instance.new("TextButton")
	self.startButton.Name = "StartButton"
	self.startButton.Size = UDim2.new(0, 200, 0, 60)
	self.startButton.Position = UDim2.new(0.5, -100, 0.6, -30)
	self.startButton.BackgroundColor3 = Color3.new(0.2, 0.6, 1)
	self.startButton.Text = "Start Game"
	self.startButton.TextSize = 24
	self.startButton.TextColor3 = Color3.new(1, 1, 1)
	self.startButton.Font = Enum.Font.GothamBold
	self.startButton.Parent = self.frame

	self.startButton.Activated:Connect(function()
		if self.onStart then
			self.onStart()
		end
	end)

	return self
end

function Menu:show()
	self.frame.Visible = true
end

function Menu:hide()
	self.frame.Visible = false
end

return Menu