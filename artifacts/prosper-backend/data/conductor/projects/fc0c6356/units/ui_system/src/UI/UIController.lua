--!strict
-- UIController.lua
-- Main UI controller for Sky Colony Defense.
-- Handles creation of HUD, Menu, and GameOver screens, and wires them to game events.

local HUD = require(script.Parent.HUD)
local Menu = require(script.Parent.Menu)
local GameOver = require(script.Parent.GameOver)

local UIController = {}
UIController.__index = UIController

-- Event names expected from the core gameplay unit (client-side BindableEvents).
-- These must match the events fired by the gameplay scripts.
local EVENT_NAMES = {
	GameStart = "GameStart",
	GameOver = "GameOver",
	ScoreUpdate = "ScoreUpdate",
	WaveUpdate = "WaveUpdate",
	HealthUpdate = "HealthUpdate",
}

function UIController.new(screenGui: ScreenGui, eventSource: Instance?)
	local self = setmetatable({}, UIController)

	self.screenGui = screenGui
	self.eventSource = eventSource or game.ReplicatedStorage

	-- Create UI components
	self.hud = HUD.new(screenGui)
	self.menu = Menu.new(screenGui)
	self.gameOver = GameOver.new(screenGui)

	-- Connect menu and gameover callbacks
	self.menu.onStart = function()
		self:_startGame()
	end
	self.gameOver.onRestart = function()
		self:_restartGame()
	end

	-- Show menu initially
	self.menu:show()
	self.hud:hide()
	self.gameOver:hide()

	-- Connect to game events
	self:_connectEvents()

	return self
end

function UIController:_connectEvents()
	local eventSource = self.eventSource

	-- Helper to safely connect to a BindableEvent
	local function connect(eventName: string, callback: (...any) -> ())
		local event = eventSource:FindFirstChild(eventName)
		if event and event:IsA("BindableEvent") then
			event.Event:Connect(callback)
		else
			warn(`[UIController] Missing BindableEvent: {eventName}`)
		end
	end

	connect(EVENT_NAMES.GameStart, function()
		self:_onGameStart()
	end)

	connect(EVENT_NAMES.GameOver, function(finalScore: number)
		self:_onGameOver(finalScore)
	end)

	connect(EVENT_NAMES.ScoreUpdate, function(score: number)
		self:_onScoreUpdate(score)
	end)

	connect(EVENT_NAMES.WaveUpdate, function(wave: number)
		self:_onWaveUpdate(wave)
	end)

	connect(EVENT_NAMES.HealthUpdate, function(health: number)
		self:_onHealthUpdate(health)
	end)
end

function UIController:_startGame()
	self.menu:hide()
	self.hud:show()
	-- Optionally fire a start event back to gameplay if needed
	-- (not required for UI unit)
end

function UIController:_restartGame()
	self.gameOver:hide()
	self.hud:show()
	-- Fire a restart event if the gameplay expects it
	local restartEvent = self.eventSource:FindFirstChild("RestartGame")
	if restartEvent and restartEvent:IsA("BindableEvent") then
		restartEvent:Fire()
	end
end

function UIController:_onGameStart()
	self.menu:hide()
	self.hud:show()
end

function UIController:_onGameOver(finalScore: number)
	self.hud:hide()
	self.gameOver:show(finalScore)
end

function UIController:_onScoreUpdate(score: number)
	if type(score) ~= "number" or score < 0 then
		warn("[UIController] Invalid score update")
		return
	end
	self.hud:updateScore(score)
end

function UIController:_onWaveUpdate(wave: number)
	if type(wave) ~= "number" or wave < 1 then
		warn("[UIController] Invalid wave update")
		return
	end
	self.hud:updateWave(wave)
end

function UIController:_onHealthUpdate(health: number)
	if type(health) ~= "number" or health < 0 then
		warn("[UIController] Invalid health update")
		return
	end
	self.hud:updateHealth(health)
end

return UIController