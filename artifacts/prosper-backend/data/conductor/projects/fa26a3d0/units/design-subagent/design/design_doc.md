# Multiplayer L3 Test – Game Design Document

## 1. Overview
**Multiplayer L3 Test** is a 2D co-op platformer with combat, movement, and progression systems. Players run, jump, collect coins, and defeat enemies across multiple levels. The game supports shared‑world multiplayer for up to 4 players, with drop‑in/drop‑out sessions.

---

## 2. Core Gameplay Mechanics

### 2.1 Movement
- **Run** – left/right with physics‑based acceleration and friction.
- **Jump** – variable height (hold to jump higher), coyote time (150 ms), jump buffering (100 ms).
- **Double Jump** – unlockable ability.
- **Dash** – short burst of speed with i‑frames (unlockable).
- **Wall Jump** – slide on walls, jump off (unlockable).

### 2.2 Combat
- **Melee Attack** – short‑range swing, deals 1 damage, knockback.
- **Ranged Attack** – projectile (unlockable), consumes mana.
- **Health & Damage** – player has 3 hearts; contact with enemies or projectiles causes damage; invulnerability frames after hit (1 s).
- **Enemies** – basic walkers, flying drones, turrets; each has distinct attack patterns.

### 2.3 Collectibles & Progression
- **Coins** – primary currency, used for unlocking abilities and cosmetic items.
- **Keys** – required to open level exit doors.
- **Secrets** – hidden areas with bonus coins and lore.
- **Progression** – players unlock abilities (double jump, dash, wall jump) by collecting a set number of coins across levels; abilities persist across sessions.

### 2.4 Multiplayer
- **Co‑op** – up to 4 players share the same world; progress is synced in real time.
- **Revive** – if one player dies, they become a ghost and can be revived by another player within 10 seconds.
- **Shared Coin Pool** – coins collected by any player contribute to the team total.
- **Lobby System** – players can join/leave anytime; host controls level selection.

---

## 3. Level Design

### 3.1 Level Structure
- **Linear** levels with branching secret areas.
- Each level has a **start**, a **main path**, and an **exit** requiring a key.
- Levels are themed: forest, cave, ice, factory, and final boss arena.

### 3.2 Level Flow
1. **Introduction** – safe area, basic platforms.
2. **Combat** – first enemy encounters.
3. **Puzzle** – gate requiring a key.
4. **Challenge** – platforming gauntlet.
5. **Boss** – optional mini‑boss at end of each world.

### 3.3 Level Metrics
- Average completion time: 5–7 minutes per level.
- Coin placement: 30–50 coins per level, with 10 in hidden areas.
- Enemy density: 8–12 per level, scaling with player count.

---

## 4. Technical Architecture (High‑Level)

### 4.1 Client‑Server Model
- **Host** authoritative for physics and enemy AI.
- **Clients** send input; host broadcasts state at 30 Hz.
- **Lag Compensation** – client‑side prediction and reconciliation.

### 4.2 Data Storage
- Player progress stored locally (JSON) and optionally synced to a backend (future).
- No server‑side persistence required for MVP.

### 4.3 Networking
- Uses UDP with WebRTC for real‑time communication.
- NAT traversal via STUN/TURN.

---

## 5. Progression System

### 5.1 Ability Unlocks
| Ability | Cost (Coins) | Effect |
|---------|--------------|--------|
| Double Jump | 100 | Allows second jump in air |
| Dash | 150 | Short burst with i‑frames |
| Wall Jump | 200 | Jump off walls |

### 5.2 Cosmetic Unlocks
- Player skins (cost 50–500 coins)
- Trail effects (cost 75–300 coins)

---

## 6. UI/UX

- **HUD** – hearts, coin counter, ability icons, minimap (optional).
- **Menus** – main menu, lobby, settings, pause.
- **Accessibility** – remappable controls, color‑blind friendly palette, subtitles for dialogue.

---

## 7. Audio Design
- Dynamic background music that intensifies during combat.
- Spatial audio for enemy sounds and environmental cues.
- Sound effects for jumps, attacks, coin pickups, and damage.

---

## 8. Future Expansion
- New worlds and enemies.
- PvP mode.
- Leaderboards.
- Cross‑platform play.

---

*This document is the authoritative design reference for the project.*