-- Configuration module for Simple Coin Simulator
return {
    -- Coin Settings
    COIN_RATE = 1, -- Coins per second base rate
    VIP_MULTIPLIER = 2, -- Game pass multiplier
    
    -- Upgrade Settings
    UPGRADES = {
        ["AutoCollector"] = {
            name = "Auto Collector",
            baseCost = 50,
            costMultiplier = 1.5,
            coinRateBonus = 1,
            description = "+1 coin/sec"
        },
        ["PetSlot"] = {
            name = "Pet Slot",
            baseCost = 500,
            costMultiplier = 2,
            petSlotsBonus = 1,
            description = "+1 pet slot"
        },
        ["RebirthMultiplier"] = {
            name = "Rebirth Boost",
            baseCost = 1000,
            costMultiplier = 1.8,
            rebirthBonus = 0.1,
            description = "+10% rebirth multiplier"
        }
    },
    
    -- Pet Settings
    PETS = {
        ["Basic"] = {
            name = "Basic Pet",
            rarity = "Common",
            multiplier = 1.0,
            cost = 100,
            color = Color3.fromRGB(150, 150, 150)
        },
        ["Rare"] = {
            name = "Rare Pet",
            rarity = "Rare",
            multiplier = 1.5,
            cost = 500,
            color = Color3.fromRGB(100, 149, 237)
        },
        ["Epic"] = {
            name = "Epic Pet",
            rarity = "Epic",
            multiplier = 2.0,
            cost = 2000,
            color = Color3.fromRGB(148, 0, 211)
        },
        ["Legendary"] = {
            name = "Legendary Pet",
            rarity = "Legendary",
            multiplier = 3.0,
            cost = 10000,
            color = Color3.fromRGB(255, 215, 0)
        },
        ["Mythical"] = {
            name = "Mythical Pet",
            rarity = "Mythical",
            multiplier = 5.0,
            cost = 50000,
            color = Color3.fromRGB(255, 69, 0)
        }
    },
    
    -- Rebirth Settings
    REBIRTH = {
        requiredCoins = 10000,
        baseMultiplier = 1.0,
        multiplierPerRebirth = 0.5,
        resetPenalty = 0.1 -- Percentage of coins lost
    },
    
    -- UI Colors (Design Spec Palette)
    UI_COLORS = {
        primary = "#F7DC6F",
        secondary = "#8BC34A",
        background = "#F2F2F2",
        surface = "#FFFFFF",
        text = "#333333",
        text_muted = "#666666",
        danger = "#FF3737",
        success = "#34C759",
        hud_bg = "#FFFFFFCC",
        hud_text = "#333333"
    },
    
    -- Font Settings
    FONTS = {
        primary = "Arial",
        mono = "JetBrains Mono",
        hud_size = 18,
        title_size = 36
    }
}