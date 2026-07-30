-- Complete pet catalog with rarities and multipliers
return {
    PET_RARITIES = {
        Common = { weight = 50, color = Color3.fromRGB(150, 150, 150), auraColor = Color3.fromRGB(100, 100, 100) },
        Rare = { weight = 30, color = Color3.fromRGB(100, 149, 237), auraColor = Color3.fromRGB(135, 206, 250) },
        Epic = { weight = 15, color = Color3.fromRGB(148, 0, 211), auraColor = Color3.fromRGB(186, 85, 211) },
        Legendary = { weight = 4, color = Color3.fromRGB(255, 215, 0), auraColor = Color3.fromRGB(255, 215, 0) },
        Mythical = { weight = 1, color = Color3.fromRGB(255, 69, 0), auraColor = Color3.fromRGB(255, 140, 0) }
    },
    
    PET_DEFINITIONS = {
        ["Basic"] = {
            name = "Basic Pet",
            rarity = "Common",
            multiplier = 1.0,
            cost = 100,
            eggCost = 50,
            spawnName = "BasicPet",
            description = "A simple companion"
        },
        ["Slime"] = {
            name = "Slime Buddy",
            rarity = "Common",
            multiplier = 1.1,
            cost = 150,
            eggCost = 75,
            spawnName = "SlimePet",
            description = "Bouncy and friendly"
        },
        ["Rock"] = {
            name = "Rock Guardian",
            rarity = "Common",
            multiplier = 1.2,
            cost = 200,
            eggCost = 100,
            spawnName = "RockPet",
            description = "Solid as a rock"
        },
        ["Fire"] = {
            name = "Fire Spirit",
            rarity = "Rare",
            multiplier = 1.5,
            cost = 500,
            eggCost = 250,
            spawnName = "FirePet",
            description = "Burns bright"
        },
        ["Water"] = {
            name = "Water Spirit",
            rarity = "Rare",
            multiplier = 1.5,
            cost = 500,
            eggCost = 250,
            spawnName = "WaterPet",
            description = "Flowing power"
        },
        ["Wind"] = {
            name = "Wind Spirit",
            rarity = "Rare",
            multiplier = 1.5,
            cost = 500,
            eggCost = 250,
            spawnName = "WindPet",
            description = "Swift and free"
        },
        ["Earth"] = {
            name = "Earth Spirit",
            rarity = "Rare",
            multiplier = 1.5,
            cost = 500,
            eggCost = 250,
            spawnName = "EarthPet",
            description = "Grounded strength"
        },
        ["Dragon"] = {
            name = "Dragon Hatchling",
            rarity = "Epic",
            multiplier = 2.0,
            cost = 2000,
            eggCost = 1000,
            spawnName = "DragonPet",
            description = "Ancient power"
        },
        ["Phoenix"] = {
            name = "Phoenix Feather",
            rarity = "Epic",
            multiplier = 2.0,
            cost = 2000,
            eggCost = 1000,
            spawnName = "PhoenixPet",
            description = "Rising from ashes"
        },
        ["Unicorn"] = {
            name = "Unicorn Horn",
            rarity = "Epic",
            multiplier = 2.0,
            cost = 2000,
            eggCost = 1000,
            spawnName = "UnicornPet",
            description = "Magical grace"
        },
        ["Golden Dragon"] = {
            name = "Golden Dragon",
            rarity = "Legendary",
            multiplier = 3.0,
            cost = 10000,
            eggCost = 5000,
            spawnName = "GoldenDragonPet",
            description = "Ultimate treasure"
        },
        ["Crystal Phoenix"] = {
            name = "Crystal Phoenix",
            rarity = "Legendary",
            multiplier = 3.0,
            cost = 10000,
            eggCost = 5000,
            spawnName = "CrystalPhoenixPet",
            description = "Pure energy"
        },
        ["Void Walker"] = {
            name = "Void Walker",
            rarity = "Legendary",
            multiplier = 3.0,
            cost = 10000,
            eggCost = 5000,
            spawnName = "VoidWalkerPet",
            description = "From beyond"
        },
        ["Cosmic Entity"] = {
            name = "Cosmic Entity",
            rarity = "Mythical",
            multiplier = 5.0,
            cost = 50000,
            eggCost = 25000,
            spawnName = "CosmicEntityPet",
            description = "Universe itself"
        },
        ["Time Lord"] = {
            name = "Time Lord",
            rarity = "Mythical",
            multiplier = 5.0,
            cost = 50000,
            eggCost = 25000,
            spawnName = "TimeLordPet",
            description = "Beyond time"
        },
        ["Reality Bender"] = {
            name = "Reality Bender",
            rarity = "Mythical",
            multiplier = 5.0,
            cost = 50000,
            eggCost = 25000,
            spawnName = "RealityBenderPet",
            description = "Changes everything"
        }
    },
    
    EGG_TYPES = {
        ["Basic"] = {
            name = "Basic Egg",
            cost = 100,
            possiblePets = {"Basic", "Slime", "Rock"},
            dropRates = { Basic = 0.6, Slime = 0.3, Rock = 0.1 }
        },
        ["Rare"] = {
            name = "Rare Egg",
            cost = 500,
            possiblePets = {"Fire", "Water", "Wind", "Earth"},
            dropRates = { Fire = 0.3, Water = 0.3, Wind = 0.2, Earth = 0.2 }
        },
        ["Epic"] = {
            name = "Epic Egg",
            cost = 2000,
            possiblePets = {"Dragon", "Phoenix", "Unicorn"},
            dropRates = { Dragon = 0.4, Phoenix = 0.3, Unicorn = 0.3 }
        },
        ["Legendary"] = {
            name = "Legendary Egg",
            cost = 10000,
            possiblePets = {"Golden Dragon", "Crystal Phoenix", "Void Walker"},
            dropRates = { ["Golden Dragon"] = 0.4, ["Crystal Phoenix"] = 0.3, ["Void Walker"] = 0.3 }
        },
        ["Mythical"] = {
            name = "Mythical Egg",
            cost = 50000,
            possiblePets = {"Cosmic Entity", "Time Lord", "Reality Bender"},
            dropRates = { ["Cosmic Entity"] = 0.4, ["Time Lord"] = 0.3, ["Reality Bender"] = 0.3 }
        }
    },
    
    function getRandomPet(rarity)
        local pets = {}
        for petId, data in pairs(self.PET_DEFINITIONS) do
            if data.rarity == rarity then
                table.insert(pets, petId)
            end
        end
        return pets[math.random(#pets)]
    end,
    
    function getDropRate(petId)
        local petData = self.PET_DEFINITIONS[petId]
        local rarityData = self.PET_RARITIES[petData.rarity]
        return rarityData.weight / 100
    end
}