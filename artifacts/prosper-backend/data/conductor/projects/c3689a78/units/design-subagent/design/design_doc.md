# Multiplayer L3 Test 2 – Design Document

## 1. Overview
Multiplayer L3 Test 2 is a 2D side‑scrolling platformer with cooperative multiplayer. Players run, jump, collect coins, and defeat enemies across multiple levels. The game supports shared‑world co‑op, allowing friends to progress together.

## 2. Core Gameplay Loop
- **Move** through levels, overcoming platforming challenges.
- **Collect** coins scattered across each level.
- **Defeat** enemies using a simple attack (e.g., stomp or projectile).
- **Reach** the level exit to unlock the next level.
- **Progress** by earning experience points (XP) from coins and enemies, which unlocks new abilities and cosmetic upgrades.

## 3. Movement & Physics
- **Run**: Left/right movement with acceleration and friction.
- **Jump**: Variable height jump (hold to jump higher). Coyote time and jump buffering for responsive feel.
- **Wall‑slide / wall‑jump**: Optional advanced mechanic to add depth.
- **Physics**: 60 Hz fixed timestep, AABB collision detection, gravity ~2000 px/s², max fall speed ~800 px/s.

## 4. Combat
- **Primary Attack**: Short‑range melee (e.g., sword swing) with a cooldown.
- **Alternative Attack**: Stomp on enemies (deals damage and bounces the player).
- **Enemies**:
  - **Walker**: Moves horizontally, changes direction at walls/edges.
  - **Flying**: Hovers in a sine‑wave pattern.
  - **Tank**: Slow, high HP, blocks melee but vulnerable to stomps.
- **Damage**: Player has 3 hearts; invincibility frames after hit. Enemies have 1–3 HP.

## 5. Coins & Collectibles
- **Coins**: Standard collectible, worth 10 XP each.
- **Gems**: Rare, worth 50 XP, often hidden in secret areas.
- **Power‑ups**:
  - **Speed Boost**: Temporary run speed increase.
  - **Shield**: Absorbs one hit.
  - **Extra Heart**: Adds one heart (max 5).

## 6. Level Design
### 6.1 Level Structure
- **Level 1 – Meadow**: Introduction to movement and basic enemies.
- **Level 2 – Caverns**: Introduces wall‑jumps and flying enemies.
- **Level 3 – Sky Fortress**: Advanced platforming, moving platforms, and tank enemies.
- **Bonus Levels**: Unlockable via collecting all gems in a level.

### 6.2 Level Elements
- Platforms (static, moving, crumbling)
- Springs (bounce pads)
- Checkpoints (respawn points)
- Hazard zones (spikes, lava)
- Secret areas (hidden passages)

### 6.3 Level Format
Levels are defined in JSON files with tilemaps (2D arrays) and metadata (spawn points, enemy placements, coin placements).

## 7. Multiplayer
### 7.1 Co‑op Mode
- Up to 4 players in a shared world.
- **Synchronization**: Client‑authoritative movement with server reconciliation; host handles physics and enemy AI.
- **Player Interaction**: Can push/pull each other, revive fallen teammates, or combine abilities (e.g., one player launches another).
- **Shared Progression**: Coins and XP are shared across all players in the session.

### 7.2 Networking
- **Transport**: WebSocket (low latency) with binary protocol.
- **State Sync**: 20 Hz snapshots of player positions, enemy states, and collectibles.
- **Lag Compensation**: Client‑side prediction and entity interpolation.

### 7.3 Matchmaking
- Simple room‑based system: players create/join rooms via a lobby UI.

## 8. Progression & Persistence
- **Player Profile**: Stores XP, unlocked levels, and cosmetic items.
- **Level Unlocks**: Beat a level to unlock the next.
- **XP System**:
  - Level 1–10: Each level requires 100 XP.
  - Level 11–20: 200 XP per level, etc.
- **Unlockables**: New character colors, hats, and emotes.

## 9. Technical Architecture
- **Game Engine**: Custom (Python + Pygame) for client; server in Python (asyncio).
- **Rendering**: Tile‑based with parallax backgrounds.
- **Audio**: Procedurally generated sound effects using PySynth; background music composed in‑house.
- **Data Storage**: JSON for levels, SQLite for player profiles.

## 10. User Interface
- **HUD**: Health, coin counter, XP bar, active power‑ups.
- **Menus**: Main menu, level select, settings, multiplayer lobby.
- **Minimap**: Optional overlay showing level layout and player positions.

## 11. Future Enhancements
- PvP mode.
- Level editor.
- Daily challenges.

## 12. Acceptance Criteria
- Core movement feels responsive (coyote time, jump buffering).
- Co‑op works with up to 4 players without desync.
- All levels are completable solo and in co‑op.
- XP and unlocks persist across sessions.
- No crashes or memory leaks during 1‑hour stress test.