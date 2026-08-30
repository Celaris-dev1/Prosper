# Roguelike Dungeon – Design Specification

## 1. Color Palette
The visual tone is dark, gritty, and atmospheric with high contrast to highlight interactive elements.

| Role | Hex Code | Usage |
|------|----------|-------|
| Background | `#1A1A2E` | Dungeon walls, deep shadows |
| Floor | `#2D2D44` | Walkable tiles, corridors |
| Accent (magic) | `#6C63FF` | Mana, portals, enchanted items |
| Danger | `#E94560` | Enemies, traps, low health |
| Gold | `#FFD700` | Loot, coins, treasure |
| Health (primary) | `#4CAF50` | Player health bar, healing items |
| UI Text | `#E0E0E0` | HUD labels, descriptions |
| Highlight | `#FF6B35` | Selected inventory slots, active effects |

## 2. HUD Layout
The HUD is minimal but informative, positioned at screen edges to avoid obstructing gameplay.

- **Top Left**: Player health bar (green → red gradient), mana bar (blue/purple).
- **Top Right**: Gold counter (icon + number), current floor/depth indicator.
- **Bottom Left**: Inventory quick-slots (4 slots) with item icons; selected slot highlighted.
- **Bottom Right**: Mini-map (if applicable) or active buff/debuff icons.
- **Center Bottom**: Contextual messages (e.g., "You found a potion!") fading after 3 seconds.

## 3. Typography
Use a pixelated, readable font for in-game text and a more ornate serif for lore/menus.

| Use Case | Font Style | Size | Weight |
|----------|------------|------|--------|
| HUD numbers | Monospace, pixelated (e.g., "Press Start 2P") | 16px | Bold |
| Item names | Pixelated sans-serif (e.g., "VT323") | 20px | Regular |
| Dialog/lore | Serif (e.g., "IM Fell English") | 24px | Italic |
| Title screen | Large pixelated (e.g., "Press Start 2P") | 48px | Bold |

## 4. Asset Prompts
Provide prompts for generating or sourcing art assets.

### 4.1 Tileset (16x16 px per tile)
- **Wall**: Dark stone with mossy cracks, subtle animated glow for hidden doors.
- **Floor**: Cobblestone with occasional dirt patches, slight noise variation.
- **Stairs**: Descending stone staircase with torch light reflection.
- **Traps**: Pressure plate with glowing runes (danger accent).

### 4.2 Sprites
- **Player**: Hooded adventurer with a lantern, 4-directional walk cycle.
- **Enemies**:
  - Skeleton: bone-white with glowing red eyes.
  - Slime: translucent green blob with pulsing core.
  - Imp: small red demon with bat wings.
- **Items**: Potion (red/green/blue), gold coin, weapon (sword/bow), armor, scroll.

### 4.3 UI Icons
- **Health/Hearts**: Heart icon with crack when damaged.
- **Mana/Energy**: Star or droplet icon.
- **Inventory**: Grid background with transparent slots.

## 5. Design Consistency Rules
- All interactive elements must have a minimum contrast ratio of 4.5:1 against background.
- HUD elements must not overlap critical gameplay areas.
- Use consistent drop shadow for floating text and icons.
- Maintain a single accent color per screen (magic or danger) to avoid visual noise.

## 6. Asset Naming Convention
- `tile_<type>.png` (e.g., `tile_wall.png`)
- `sprite_<entity>_<state>.png` (e.g., `sprite_player_walk1.png`)
- `ui_<element>.png` (e.g., `ui_healthbar.png`)
- `icon_<item>.png` (e.g., `icon_potion_red.png`)

This specification is consumed by all downstream systems (core game, rendering, UI, audio) to ensure a cohesive visual and interactive experience.