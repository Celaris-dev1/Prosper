# Leaf Runner - Game Design Document

## Overview
**Title:** Leaf Runner
**Genre:** 2D Platformer
**Platform:** Web (Phaser 3)
**Target Audience:** Casual gamers, ages 8+

## Core Concept
A small leaf character navigates through scrolling forest levels, collecting glowing acorns for points while avoiding or stomping on enemy creatures. Features include:
- Single-button control (run/jump/double-jump)
- Infinite runner mechanics with procedural level generation
- Score-based progression with acorn collection
- Enemy stomping with bounce mechanics

## Gameplay Mechanics
### Controls
- **Space/Up Arrow:** Jump (single press)
- **Double Tap Space/Up Arrow:** Double jump (mid-air)
- **Left/Right Arrows:** Move horizontally

### Movement
- **Run Speed:** 200 pixels/second (base)
- **Jump Height:** 300 pixels (first jump), 250 pixels (double jump)
- **Gravity:** 800 pixels/second²
- **Terminal Velocity:** 400 pixels/second (downward)

### Scoring
- **Acorn Collection:** +10 points per acorn
- **Enemy Stomp:** +20 points
- **Combo Multiplier:** 1.5x for consecutive acorns (resets after 3 seconds without collection)

### Level Progression
- **Scrolling Speed:** 150 pixels/second (base, increases by 10% every 1000 points)
- **Level Segments:** 5000 pixels long, procedurally generated from templates
- **Difficulty Scaling:** Enemy density increases with score

## Visual Style
- **Theme:** Autumn forest with vibrant colors
- **Art Style:** Pixel art (16x16 base tiles)
- **Color Palette:**
  - Leaf: #FF8C00 (primary), #FFD700 (highlight)
  - Forest: #228B22 (trees), #8B4513 (trunks)
  - Acorns: #FFD700 (glow), #8B4513 (base)
  - Enemies: #8B0000 (spiders), #4B0082 (beetles)

## Audio Design
- **Background Music:** Soft acoustic guitar (looping)
- **SFX:**
  - Jump: Light "boing" sound
  - Double Jump: Higher-pitched "boing"
  - Acorn Collection: Chime sound
  - Enemy Stomp: Squish sound
  - Player Death: Leaf rustling

## Technical Constraints
- **Frame Rate:** 60 FPS target
- **Resolution:** 800x600 (scalable)
- **Asset Limits:**
  - Max 50 sprites on screen
  - Max 2MB total asset size
- **Browser Support:** Chrome, Firefox, Safari (latest 2 versions)

## File References
- Level layouts: [level_layouts.json](./level_layouts.json)
- Asset list: [asset_list.md](./asset_list.md)
- Mechanics spec: [mechanics_spec.md](./mechanics_spec.md)