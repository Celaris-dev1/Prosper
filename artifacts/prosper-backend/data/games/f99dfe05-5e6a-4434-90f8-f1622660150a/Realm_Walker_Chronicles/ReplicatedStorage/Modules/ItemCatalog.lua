-- Item catalog module for Realm Walker Chronicles
local ItemCatalog = {}

-- Item definitions
ItemCatalog.Items = {
    ["Sword"] = {
        ["Name"] = "Sword",
        ["Description"] = "A basic sword.",
        ["Stats"] = {
            ["Strength"] = 10,
            ["Agility"] = 5,
            ["Intelligence"] = 0,
        },
    },
    ["Shield"] = {
        ["Name"] = "Shield",
        ["Description"] = "A basic shield.",
        ["Stats"] = {
            ["Strength"] = 5,
            ["Agility"] = 10,
            ["Intelligence"] = 0,
        },
    },
}

return ItemCatalog