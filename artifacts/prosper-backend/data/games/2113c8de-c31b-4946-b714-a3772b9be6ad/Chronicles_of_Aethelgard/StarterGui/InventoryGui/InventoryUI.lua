-- @module InventoryUI
-- @description Inventory grid UI with drag and drop

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ScreenGui = game.StarterGui.ScreenGui

local function onPlayerAdded(player: Player)
    -- Create UI for player
    local inventoryUI = Instance.new("Frame")
    inventoryUI.Name = "InventoryUI"
    inventoryUI.Parent = ScreenGui
    inventoryUI.Size = UDim2.new(0, 200, 0, 200)
    inventoryUI.Position = UDim2.new(0, 10, 0, 120)

    local inventoryGrid = Instance.new("Frame")
    inventoryGrid.Name = "InventoryGrid"
    inventoryGrid.Parent = inventoryUI
    inventoryGrid.Size = UDim2.new(0, 180, 0, 180)
    inventoryGrid.Position = UDim2.new(0, 10, 0, 10)

    local item1 = Instance.new("Frame")
    item1.Name = "Item1"
    item1.Parent = inventoryGrid
    item1.Size = UDim2.new(0, 50, 0, 50)
    item1.Position = UDim2.new(0, 10, 0, 10)

    local item2 = Instance.new("Frame")
    item2.Name = "Item2"
    item2.Parent = inventoryGrid
    item2.Size = UDim2.new(0, 50, 0, 50)
    item2.Position = UDim2.new(0, 70, 0, 10)

    local item3 = Instance.new("Frame")
    item3.Name = "Item3"
    item3.Parent = inventoryGrid
    item3.Size = UDim2.new(0, 50, 0, 50)
    item3.Position = UDim2.new(0, 130, 0, 10)

    local item4 = Instance.new("Frame")
    item4.Name = "Item4"
    item4.Parent = inventoryGrid
    item4.Size = UDim2.new(0, 50, 0, 50)
    item4.Position = UDim2.new(0, 10, 0, 70)

    local item5 = Instance.new("Frame")
    item5.Name = "Item5"
    item5.Parent = inventoryGrid
    item5.Size = UDim2.new(0, 50, 0, 50)
    item5.Position = UDim2.new(0, 70, 0, 70)

    local item6 = Instance.new("Frame")
    item6.Name = "Item6"
    item6.Parent = inventoryGrid
    item6.Size = UDim2.new(0, 50, 0, 50)
    item6.Position = UDim2.new(0, 130, 0, 70)

    local item7 = Instance.new("Frame")
    item7.Name = "Item7"
    item7.Parent = inventoryGrid
    item7.Size = UDim2.new(0, 50, 0, 50)
    item7.Position = UDim2.new(0, 10, 0, 130)

    local item8 = Instance.new("Frame")
    item8.Name = "Item8"
    item8.Parent = inventoryGrid
    item8.Size = UDim2.new(0, 50, 0, 50)
    item8.Position = UDim2.new(0, 70, 0, 130)

    local item9 = Instance.new("Frame")
    item9.Name = "Item9"
    item9.Parent = inventoryGrid
    item9.Size = UDim2.new(0, 50, 0, 50)
    item9.Position = UDim2.new(0, 130, 0, 130)

    local item10 = Instance.new("Frame")
    item10.Name = "Item10"
    item10.Parent = inventoryGrid
    item10.Size = UDim2.new(0, 50, 0, 50)
    item10.Position = UDim2.new(0, 10, 0, 150)

    local item11 = Instance.new("Frame")
    item11.Name = "Item11"
    item11.Parent = inventoryGrid
    item11.Size = UDim2.new(0, 50, 0, 50)
    item11.Position = UDim2.new(0, 70, 0, 150)

    local item12 = Instance.new("Frame")
    item12.Name = "Item12"
    item12.Parent = inventoryGrid
    item12.Size = UDim2.new(0, 50, 0, 50)
    item12.Position = UDim2.new(0, 130, 0, 150)

    local item13 = Instance.new("Frame")
    item13.Name = "Item13"
    item13.Parent = inventoryGrid
    item13.Size = UDim2.new(0, 50, 0, 50)
    item13.Position = UDim2.new(0, 10, 0, 170)

    local item14 = Instance.new("Frame")
    item14.Name = "Item14"
    item14.Parent = inventoryGrid
    item14.Size = UDim2.new(0, 50, 0, 50)
    item14.Position = UDim2.new(0, 70, 0, 170)

    local item15 = Instance.new("Frame")
    item15.Name = "Item15"
    item15.Parent = inventoryGrid
    item15.Size = UDim2.new(0, 50, 0, 50)
    item15.Position = UDim2.new(0, 130, 0, 170)

    local item16 = Instance.new("Frame")
    item16.Name = "Item16"
    item16.Parent = inventoryGrid
    item16.Size = UDim2.new(0, 50, 0, 50)
    item16.Position = UDim2.new(0, 10, 0, 190)

    local item17 = Instance.new("Frame")
    item17.Name = "Item17"
    item17.Parent = inventoryGrid
    item17.Size = UDim2.new(0, 50, 0, 50)
    item17.Position = UDim2.new(0, 70, 0, 190)

    local item18 = Instance.new("Frame")
    item18.Name = "Item18"
    item18.Parent = inventoryGrid
    item18.Size = UDim2.new(0, 50, 0, 50)
    item18.Position = UDim2.new(0, 130, 0, 190)

    local item19 = Instance.new("Frame")
    item19.Name = "Item19"
    item19.Parent = inventoryGrid
    item19.Size = UDim2.new(0, 50, 0, 50)
    item19.Position = UDim2.new(0, 10, 0, 210)

    local item20 = Instance.new("Frame")
    item20.Name = "Item20"
    item20.Parent = inventoryGrid
    item20.Size = UDim2.new(0, 50, 0, 50)
    item20.Position = UDim2.new(0, 70, 0, 210)

    local item21 = Instance.new("Frame")
    item21.Name = "Item21"
    item21.Parent = inventoryGrid
    item21.Size = UDim2.new(0, 50, 0, 50)
    item21.Position = UDim2.new(0, 130, 0, 210)

    local item22 = Instance.new("Frame")
    item22.Name = "Item22"
    item22.Parent = inventoryGrid
    item22.Size = UDim2.new(0, 50, 0, 50)
    item22.Position = UDim2.new(0, 10, 0, 230)

    local item23 = Instance.new("Frame")
    item23.Name = "Item23"
    item23.Parent = inventoryGrid
    item23.Size = UDim2.new(0, 50, 0, 50)
    item23.Position = UDim2.new(0, 70, 0, 230)

    local item24 = Instance.new("Frame")
    item24.Name = "Item24"
    item24.Parent = inventoryGrid
    item24.Size = UDim2.new(0, 50, 0, 50)
    item24.Position = UDim2.new(0, 130, 0, 230)

    local item25 = Instance.new("Frame")
    item25.Name = "Item25"
    item25.Parent = inventoryGrid
    item25.Size = UDim2.new(0, 50, 0, 50)
    item25.Position = UDim2.new(0, 10, 0, 250)

    local item26 = Instance.new("Frame")
    item26.Name = "Item26"
    item26.Parent = inventoryGrid
    item26.Size = UDim2.new(0, 50, 0, 50)
    item26.Position = UDim2.new(0, 70, 0, 250)

    local item27 = Instance.new("Frame")
    item27.Name = "Item27"
    item27.Parent = inventoryGrid
    item27.Size = UDim2.new(0, 50, 0, 50)
    item27.Position = UDim2.new(0, 130, 0, 250)

    local item28 = Instance.new("Frame")
    item28.Name = "Item28"
    item28.Parent = inventoryGrid
    item28.Size = UDim2.new(0, 50, 0, 50)
    item28.Position = UDim2.new(0, 10, 0, 270)

    local item29 = Instance.new("Frame")
    item29.Name = "Item29"
    item29.Parent = inventoryGrid
    item29.Size = UDim2.new(0, 50, 0, 50)
    item29.Position = UDim2.new(0, 70, 0, 270)

    local item30 = Instance.new("Frame")
    item30.Name = "Item30"
    item30.Parent = inventoryGrid
    item30.Size = UDim2.new(0, 50, 0, 50)
    item30.Position = UDim2.new(0, 130, 0, 270)

    local item31 = Instance.new("Frame")
    item31.Name = "Item31"
    item31.Parent = inventoryGrid
    item31.Size = UDim2.new(0, 50, 0, 50)
    item31.Position = UDim2.new(0, 10, 0, 290)

    local item32 = Instance.new("Frame")
    item32.Name = "Item32"
    item32.Parent = inventoryGrid
    item32.Size = UDim2.new(0, 50, 0, 50)
    item32.Position = UDim2.new(0, 70, 0, 290)

    local item33 = Instance.new("Frame")
    item33.Name = "Item33"
    item33.Parent = inventoryGrid
    item33.Size = UDim2.new(0, 50, 0, 50)
    item33.Position = UDim2.new(0, 130, 0, 290)

    local item34 = Instance.new("Frame")
    item34.Name = "Item34"
    item34.Parent = inventoryGrid
    item34.Size = UDim2.new(0, 50, 0, 50)
    item34.Position = UDim2.new(0, 10, 0, 310)

    local item35 = Instance.new("Frame")
    item35.Name = "Item35"
    item35.Parent = inventoryGrid
    item35.Size = UDim2.new(0, 50, 0, 50)
    item35.Position = UDim2.new(0, 70, 0, 310)

    local item36 = Instance.new("Frame")
    item36.Name = "Item36"
    item36.Parent = inventoryGrid
    item36.Size = UDim2.new(0, 50, 0, 50)
    item36.Position = UDim2.new(0, 130, 0, 310)

    local item37 = Instance.new("Frame")
    item37.Name = "Item37"
    item37.Parent = inventoryGrid
    item37.Size = UDim2.new(0, 50, 0, 50)
    item37.Position = UDim2.new(0, 10, 0, 330)

    local item38 = Instance.new("Frame")
    item38.Name = "Item38"
    item38.Parent = inventoryGrid
    item38.Size = UDim2.new(0, 50, 0, 50)
    item38.Position = UDim2.new(0, 70, 0, 330)

    local item39 = Instance.new("Frame")
    item39.Name = "Item39"
    item39.Parent = inventoryGrid
    item39.Size = UDim2.new(0, 50, 0, 50)
    item39.Position = UDim2.new(0, 130, 0, 330)

    local item40 = Instance.new("Frame")
    item40.Name = "Item40"
    item40.Parent = inventoryGrid
    item40.Size = UDim2.new(0, 50, 0, 50)
    item40.Position = UDim2.new(0, 10, 0, 350)

    local item41 = Instance.new("Frame")
    item41.Name = "Item41"
    item41.Parent = inventoryGrid
    item41.Size = UDim2.new(0, 50, 0, 50)
    item41.Position = UDim2.new(0, 70, 0, 350)

    local item42 = Instance.new("Frame")
    item42.Name = "Item42"
    item42.Parent = inventoryGrid
    item42.Size = UDim2.new(0, 50, 0, 50)
    item42.Position = UDim2.new(0, 130, 0, 350)

    local item43 = Instance.new("Frame")
    item43.Name = "Item43"
    item43.Parent = inventoryGrid
    item43.Size = UDim2.new(0, 50, 0, 50)
    item43.Position = UDim2.new(0, 10, 0, 370)

    local item44 = Instance.new("Frame")
    item44.Name = "Item44"
    item44.Parent = inventoryGrid
    item44.Size = UDim2.new(0, 50, 0, 50)
    item44.Position = UDim2.new(0, 70, 0, 370)

    local item45 = Instance.new("Frame")
    item45.Name = "Item45"
    item45.Parent = inventoryGrid
    item45.Size = UDim2.new(0, 50, 0, 50)
    item45.Position = UDim2.new(0, 130, 0, 370)

    local item46 = Instance.new("Frame")
    item46.Name = "Item46"
    item46.Parent = inventoryGrid
    item46.Size = UDim2.new(0, 50, 0, 50)
    item46.Position = UDim2.new(0, 10, 0, 390)

    local item47 = Instance.new("Frame")
    item47.Name = "Item47"
    item47.Parent = inventoryGrid
    item47.Size = UDim2.new(0, 50, 0, 50)
    item47.Position = UDim2.new(0, 70, 0, 390)

    local item48 = Instance.new("Frame")
    item48.Name = "Item48"
    item48.Parent = inventoryGrid
    item48.Size = UDim2.new(0, 50, 0, 50)
    item48.Position = UDim2.new(0, 130, 0, 390)

    local item49 = Instance.new("Frame")
    item49.Name = "Item49"
    item49.Parent = inventoryGrid
    item49.Size = UDim2.new(0, 50, 0, 50)
    item49.Position = UDim2.new(0, 10, 0, 410)

    local item50 = Instance.new("Frame")
    item50.Name = "Item50"
    item50.Parent = inventoryGrid
    item50.Size = UDim2.new(0, 50, 0, 50)
    item50.Position = UDim2.new(0, 70, 0, 410)

    local item51 = Instance.new("Frame")
    item51.Name = "Item51"
    item51.Parent = inventoryGrid
    item51.Size = UDim2.new(0, 50, 0, 50)
    item51.Position = UDim2.new(0, 130, 0, 410)

    local item52 = Instance.new("Frame")
    item52.Name = "Item52"
    item52.Parent = inventoryGrid
    item52.Size = UDim2.new(0, 50, 0, 50)
    item52.Position = UDim2.new(0, 10, 0, 430)

    local item53 = Instance.new("Frame")
    item53.Name = "Item53"
    item53.Parent = inventoryGrid
    item53.Size = UDim2.new(0, 50, 0, 50)
    item53.Position = UDim2.new(0, 70, 0, 430)

    local item54 = Instance.new("Frame")
    item54.Name = "Item54"
    item54.Parent = inventoryGrid
    item54.Size = UDim2.new(0, 50, 0, 50)
    item54.Position = UDim2.new(0, 130, 0, 430)

    local item55 = Instance.new("Frame")
    item55.Name = "Item55"
    item55.Parent = inventoryGrid
    item55.Size = UDim2.new(0, 50, 0, 50)
    item55.Position = UDim2.new(