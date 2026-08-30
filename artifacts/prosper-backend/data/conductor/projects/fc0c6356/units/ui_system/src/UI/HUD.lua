-- HUD.lua
-- Handles the in-game heads-up display: score, wave, health, and ammo.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local UIUtils = require(script.Parent.UIUtils)

local HUD = {}
HUD.__index = HUD

-- Creates a new HUD instance
function HUD.new(screenGui: ScreenGui)
	local self = setmetatable({}, HUD)
	self.screenGui = screenGui
	self.elements = {}
	self:CreateElements()
	self:ConnectEvents()
	return self
end

-- Creates all HUD elements
function HUD:CreateElements()
	-- Main HUD container (top-left corner)
	self.container = UIUtils.CreateFrame(self.screenGui, UDim2.new(0, 300, 0, 150), UDim2.new(0, 10, 0, 10), 0.3)

	-- Score label
	self.scoreLabel = UIUtils.CreateLabel(self.container, "Score: 0", UDim2.new(1, -20, 0, 30), UDim2.new(0, 10, 0, 10), 20)
	self.elements.score = self.scoreLabel

	-- Wave label
	self.waveLabel = UIUtils.CreateLabel(self.container, "Wave: 1", UDim2.new(1, -20, 0, 30), UDim2.new(0, 10, 0, 40), 20)
	self.elements.wave = self.waveLabel

	-- Health bar
	local healthBarFrame, healthFill = UIUtils.CreateProgressBar(self.container, UDim2.new(1, -20, 0, 20), UDim2.new(0, 10, 0, 80), UIUtils.Theme.Danger)
	self.healthFill = healthFill
	self.elements.health = healthBarFrame

	-- Ammo label (if applicable)
	self.ammoLabel = UIUtils.CreateLabel(self.container, "Ammo: ∞", UDim2.new(1, -20, 0, 30), UDim2.new(0, 10, 0, 110), 20)
	self.elements.ammo = self.ammoLabel
end

-- Connects to game events (assumes core_gameplay exposes these in ReplicatedStorage)
function HUD:ConnectEvents()
	local gameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
	if not gameEvents then
		warn("[HUD] GameEvents not found; HUD will not update.")
		return
	end

	-- Score changed
	local scoreChanged = gameEvents:FindFirstChild("ScoreChanged")
	if scoreChanged then
		scoreChanged.Event:Connect(function(newScore)
			self:SetScore(newScore)
		end)
	end

	-- Wave changed
	local waveChanged = gameEvents:FindFirstChild("WaveChanged")
	if waveChanged then
		waveChanged.Event:Connect(function(newWave)
			self:SetWave(newWave)
		end)
	end

	-- Health changed
	local healthChanged = gameEvents:FindFirstChild("HealthChanged")
	if healthChanged then
		healthChanged.Event:Connect(function(newHealth, maxHealth)
			self:SetHealth(newHealth, maxHealth)
		end)
	end

	-- Ammo changed (optional)
	local ammoChanged = gameEvents:FindFirstChild("AmmoChanged")
	if ammoChanged then
		ammoChanged.Event:Connect(function(newAmmo)
			self:SetAmmo(newAmmo)
		end)
	end
end

-- Updates the score display
function HUD:SetScore(score: number)
	score = tonumber(score) or 0
	self.scoreLabel.Text = "Score: " .. UIUtils.FormatNumber(score)
end

-- Updates the wave display
function HUD:SetWave(wave: number)
	wave = tonumber(wave) or 1
	self.waveLabel.Text = "Wave: " .. tostring(wave)
end

-- Updates the health bar
function HUD:SetHealth(health: number, maxHealth: number)
	health = tonumber(health) or 0
	maxHealth = tonumber(maxHealth) or 100
	local ratio = health / maxHealth
	UIUtils.UpdateProgressBar(self.healthFill, ratio)
end

-- Updates the ammo display
function HUD:SetAmmo(ammo: number)
	ammo = tonumber(ammo)
	if ammo == nil then
		self.ammoLabel.Text = "Ammo: ∞"
	else
		self.ammoLabel.Text = "Ammo: " .. tostring(ammo)
	end
end

-- Shows/hides the HUD
function HUD:SetVisible(visible: boolean)
	self.container.Visible = visible
end

return HUD