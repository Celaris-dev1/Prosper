--!strict
local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local MarketplaceService = game:GetService("MarketplaceService")

local DataStore = DataStoreService:GetDataStore("CelarisSaveData_v1")
local ReceiptStore = DataStoreService:GetDataStore("CelarisReceipts_v1")

local function saveData(player: Player)
	local userId = player.UserId
	local success, err = pcall(function()
		DataStore:SetAsync(userId, {
			Level = 1,
			XP = 0,
			Inventory = {},
			Quests = {}
		})
	end)
	if not success then warn("Save failed: " .. tostring(err)) end
end

local function loadData(player: Player)
	local userId = player.UserId
	local success, data = pcall(function()
		return DataStore:GetAsync(userId)
	end)
	if success and data then
		-- Apply data to player
		print("Loaded data for " .. player.Name)
	else
		-- Initialize new player
		saveData(player)
	end
end

local function processReceipt(receiptInfo: any): Enum.ProductPurchaseDecision
	local productId = receiptInfo.PurchaseId
	local purchasedUserId = receiptInfo.PurchasedUserId
	
	-- Validate purchase
	-- Grant premium currency or items
	-- Save immediately
	saveData(Players:GetPlayerByUserId(purchasedUserId))
	
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

MarketplaceService.ProcessReceipt = processReceipt

Players.PlayerAdded:Connect(function(player)
	loadData(player)
end)

Players.PlayerRemoving:Connect(function(player)
	saveData(player)
end)

game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		saveData(player)
	end
end)

print("DataManager initialized.")