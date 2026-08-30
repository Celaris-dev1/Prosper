-- Menus.lua
-- Handles main menu, pause menu, and game over screen.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local UIUtils = require(script.Parent.UIUtils)

local Menus = {}
Menus.__index = Menus

-- Creates a new Menus instance
function Menus.new(screenGui: ScreenGui)
	local self = setmetatable({}, Menus)
	self.screenGui = screenGui
	self.currentState = "menu" -- menu, playing, paused, gameover
	self:CreateMainMenu()
	self:CreatePauseMenu()
	self:CreateGameOverScreen()
	self:ConnectEvents()
	self:ShowMainMenu()
	return self
end

-- Creates the main menu
function Menus:CreateMainMenu()
	self.mainMenu = UIUtils.CreateFrame(self.screenGui, UDim2.new(0, 400, 0, 300), UDim2.new(0.5, -200, 0.5, -150), 0.2)
	UIUtils.CreateLabel(self.mainMenu, "SKY COLONY DEFENSE", UDim2.new(1, -20, 0, 60), UDim2.new(0, 10, 0, 20), 36, UIUtils.Theme.Secondary)

	local startButton = UIUtils.CreateButton(self.mainMenu, "Start Game", UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 0, 100), function()
		self:StartGame()
	end)
	startButton.Parent = self.mainMenu

	local quitButton = UIUtils.CreateButton(self.mainMenu, "Quit", UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 0, 170), function()
		game:Shutdown()
	end)
	quitButton.Parent = self.mainMenu
end

-- Creates the pause menu
function Menus:CreatePauseMenu()
	self.pauseMenu = UIUtils.CreateFrame(self.screenGui, UDim2.new(0, 400, 0, 250), UDim2.new(0.5, -200, 0.5, -125), 0.2)
	self.pauseMenu.Visible = false
	UIUtils.CreateLabel(self.pauseMenu, "PAUSED", UDim2.new(1, -20, 0, 50), UDim2.new(0, 10, 0, 20), 36, UIUtils.Theme.Secondary)

	local resumeButton = UIUtils.CreateButton(self.pauseMenu, "Resume", UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 0, 80), function()
		self:ResumeGame()
	end)
	resumeButton.Parent = self.pauseMenu

	local quitButton = UIUtils.CreateButton(self.pauseMenu, "Quit to Menu", UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 0, 150), function()
		self:QuitToMenu()
	end)
	quitButton.Parent = self.pauseMenu
end

-- Creates the game over screen
function Menus:CreateGameOverScreen()
	self.gameOverScreen = UIUtils.CreateFrame(self.screenGui, UDim2.new(0, 400, 0, 300), UDim2.new(0.5, -200, 0.5, -150), 0.2)
	self.gameOverScreen.Visible = false
	UIUtils.CreateLabel(self.gameOverScreen, "GAME OVER", UDim2.new(1, -20, 0, 60), UDim2.new(0, 10, 0, 20), 36, UIUtils.Theme.Danger)

	self.finalScoreLabel = UIUtils.CreateLabel(self.gameOverScreen, "Final Score: 0", UDim2.new(1, -20, 0, 40), UDim2.new(0, 10, 0, 90), 24)
	self.finalScoreLabel.Parent = self.gameOverScreen

	local restartButton = UIUtils.CreateButton(self.gameOverScreen, "Restart", UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 0, 160), function()
		self:RestartGame()
	end)
	restartButton.Parent = self.gameOverScreen

	local menuButton = UIUtils.CreateButton(self.gameOverScreen, "Main Menu", UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 0, 230), function()
		self:QuitToMenu()
	end)
	menuButton.Parent = self.gameOverScreen
end

-- Connects to game events and input
function Menus:ConnectEvents()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local gameStateChanged = gameEvents:FindFirstChild("GameStateChanged")
		if gameStateChanged then
			gameStateChanged.Event:Connect(function(newState)
				self:OnGameStateChanged(newState)
			end)
		end

		local gameOver = gameEvents:FindFirstChild("GameOver")
		if gameOver then
			gameOver.Event:Connect(function(finalScore)
				self:ShowGameOver(finalScore)
			end)
		end
	end

	-- Pause input (P key)
	UserInputService.InputBegan:Connect(function(input, gameProcessed)
		if gameProcessed then return end
		if input.KeyCode == Enum.KeyCode.P then
			if self.currentState == "playing" then
				self:PauseGame()
			elseif self.currentState == "paused" then
				self:ResumeGame()
			end
		end
	end)
end

-- Handles game state changes from core_gameplay
function Menus:OnGameStateChanged(newState: string)
	if newState == "playing" then
		self:ShowHUD()
	elseif newState == "menu" then
		self:ShowMainMenu()
	elseif newState == "paused" then
		self:ShowPauseMenu()
	elseif newState == "gameover" then
		-- GameOver event will handle this
	end
end

-- Shows the main menu
function Menus:ShowMainMenu()
	self.mainMenu.Visible = true
	self.pauseMenu.Visible = false
	self.gameOverScreen.Visible = false
	self.currentState = "menu"
end

-- Shows the pause menu
function Menus:ShowPauseMenu()
	self.mainMenu.Visible = false
	self.pauseMenu.Visible = true
	self.gameOverScreen.Visible = false
	self.currentState = "paused"
end

-- Shows the game over screen
function Menus:ShowGameOver(finalScore: number)
	self.mainMenu.Visible = false
	self.pauseMenu.Visible = false
	self.gameOverScreen.Visible = true
	self.finalScoreLabel.Text = "Final Score: " .. UIUtils.FormatNumber(finalScore or 0)
	self.currentState = "gameover"
end

-- Shows the HUD (hides all menus)
function Menus:ShowHUD()
	self.mainMenu.Visible = false
	self.pauseMenu.Visible = false
	self.gameOverScreen.Visible = false
	self.currentState = "playing"
end

-- Starts the game (sends event to core_gameplay)
function Menus:StartGame()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local startGame = gameEvents:FindFirstChild("StartGame")
		if startGame then
			startGame:FireServer()
		end
	end
	self:ShowHUD()
end

-- Pauses the game
function Menus:PauseGame()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local pauseGame = gameEvents:FindFirstChild("PauseGame")
		if pauseGame then
			pauseGame:FireServer()
		end
	end
	self:ShowPauseMenu()
end

-- Resumes the game
function Menus:ResumeGame()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local resumeGame = gameEvents:FindFirstChild("ResumeGame")
		if resumeGame then
			resumeGame:FireServer()
		end
	end
	self:ShowHUD()
end

-- Restarts the game
function Menus:RestartGame()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local restartGame = gameEvents:FindFirstChild("RestartGame")
		if restartGame then
			restartGame:FireServer()
		end
	end
	self:ShowHUD()
end

-- Quits to main menu
function Menus:QuitToMenu()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if gameEvents then
		local quitToMenu = gameEvents:FindFirstChild("QuitToMenu")
		if quitToMenu then
			quitToMenu:FireServer()
		end
	end
	self:ShowMainMenu()
end

return Menus