python
"""
Constants for the Inventory System.
All item definitions, slot limits, and stack sizes are centralized here.
"""

# Equipment slot identifiers
SLOT_WEAPON = "weapon"
SLOT_ARMOR = "armor"
SLOT_HELMET = "helmet"
SLOT_SHIELD = "shield"
SLOT_BOOTS = "boots"
SLOT_ACCESSORY = "accessory"

# Maximum number of items per inventory (excluding equipment slots)
MAX_INVENTORY_SLOTS = 40

# Maximum stack size for stackable items (non-equipment)
MAX_STACK_SIZE = 99

# Loot drop probability (0.0 to 1.0) and rarity weights
LOOT_BASE_DROP_CHANCE = 0.15
LOOT_RARITY_WEIGHTS = {
    "common": 70,
    "rare": 20,
    "epic": 8,
    "legendary": 2
}

# Item types
ITEM_TYPE_WEAPON = "weapon"
ITEM_TYPE_ARMOR = "armor"
ITEM_TYPE_CONSUMABLE = "consumable"
ITEM_TYPE_MATERIAL = "material"

# Item database (simplified; in production this would come from a data store)
ITEM_CATALOG = {
    # Item ID: (name, type, stackable, max_stack, equipment_slot or None, rarity)
    "w_001": ("Pistol", ITEM_TYPE_WEAPON, False, 1, SLOT_WEAPON, "common"),
    "w_002": ("Rifle", ITEM_TYPE_WEAPON, False, 1, SLOT_WEAPON, "rare"),
    "a_001": ("Leather Armor", ITEM_TYPE_ARMOR, False, 1, SLOT_ARMOR, "common"),
    "a_002": ("Steel Armor", ITEM_TYPE_ARMOR, False, 1, SLOT_ARMOR, "rare"),
    "h_001": ("Iron Helmet", ITEM_TYPE_ARMOR, False, 1, SLOT_HELMET, "common"),
    "s_001": ("Wooden Shield", ITEM_TYPE_ARMOR, False, 1, SLOT_SHIELD, "common"),
    "b_001": ("Leather Boots", ITEM_TYPE_ARMOR, False, 1, SLOT_BOOTS, "common"),
    "c_001": ("Health Potion", ITEM_TYPE_CONSUMABLE, True, 20, None, "common"),
    "c_002": ("Mana Potion", ITEM_TYPE_CONSUMABLE, True, 20, None, "common"),
    "m_001": ("Iron Ore", ITEM_TYPE_MATERIAL, True, 99, None, "common"),
    "m_002": ("Gold Ingot", ITEM_TYPE_MATERIAL, True, 99, None, "rare"),
}