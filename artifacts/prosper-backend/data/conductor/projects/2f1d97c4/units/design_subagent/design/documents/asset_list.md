# Leaf Runner - Asset List

## Sprites
| ID | File | Dimensions | Description | Frames | Notes |
|----|------|------------|-------------|--------|-------|
| `leaf_idle` | `assets/sprites/leaf/idle.png` | 32x32 | Leaf character idle animation | 4 | Looping |
| `leaf_run` | `assets/sprites/leaf/run.png` | 32x32 | Leaf character running animation | 6 | Looping |
| `leaf_jump` | `assets/sprites/leaf/jump.png` | 32x32 | Leaf character jumping | 1 | Static |
| `leaf_double_jump` | `assets/sprites/leaf/double_jump.png` | 32x32 | Leaf character double jump | 1 | Static |
| `leaf_fall` | `assets/sprites/leaf/fall.png` | 32x32 | Leaf character falling | 1 | Static |
| `acorn` | `assets/sprites/collectibles/acorn.png` | 16x16 | Regular acorn | 1 | Static |
| `glowing_acorn` | `assets/sprites/collectibles/glowing_acorn.png` | 16x16 | Special acorn with glow effect | 4 | Animated glow |
| `spider` | `assets/sprites/enemies/spider.png` | 32x32 | Spider enemy | 4 | Walking animation |
| `beetle` | `assets/sprites/enemies/beetle.png` | 32x32 | Beetle enemy | 4 | Walking animation |
| `spider_death` | `assets/sprites/enemies/spider_death.png` | 32x32 | Spider death animation | 3 | Non-looping |
| `beetle_death` | `assets/sprites/enemies/beetle_death.png` | 32x32 | Beetle death animation | 3 | Non-looping |

## Tilesets
| ID | File | Tile Size | Description | Tiles |
|----|------|-----------|-------------|-------|
| `terrain` | `assets/tilesets/terrain.png` | 16x16 | Ground, platforms, hazards | 20 |
| `background` | `assets/tilesets/background.png` | 32x32 | Forest background elements | 15 |

## Audio
| ID | File | Type | Description | Loop |
|----|------|------|-------------|------|
| `bgm_forest` | `assets/audio/music/forest.mp3` | Music | Background forest music | Yes |
| `sfx_jump` | `assets/audio/sfx/jump.mp3` | SFX | Jump sound | No |
| `sfx_double_jump` | `assets/audio/sfx/double_jump.mp3` | SFX | Double jump sound | No |
| `sfx_collect` | `assets/audio/sfx/collect.mp3` | SFX | Acorn collection sound | No |
| `sfx_stomp` | `assets/audio/sfx/stomp.mp3` | SFX | Enemy stomp sound | No |
| `sfx_death` | `assets/audio/sfx/death.mp3` | SFX | Player death sound | No |
| `sfx_combo` | `assets/audio/sfx/combo.mp3` | SFX | Combo multiplier sound | No |

## UI Assets
| ID | File | Dimensions | Description |
|----|------|------------|-------------|
| `ui_score` | `assets/ui/score.png` | 128x32 | Score display background |
| `ui_acorn_icon` | `assets/ui/acorn_icon.png` | 16x16 | Acorn icon for UI |
| `ui_health` | `assets/ui/health.png` | 32x32 | Health indicator |
| `font_pixel` | `assets/fonts/pixel.ttf` | N/A | Pixel font for text |

## Particle Effects
| ID | Description | Properties |
|----|-------------|------------|
| `acorn_sparkle` | Sparkle effect when collecting acorns | Color: #FFD700, Size: 4-8px, Duration: 0.5s |
| `jump_dust` | Dust effect when landing | Color: #8B4513, Size: 2-4px, Duration: 0.3s |
| `enemy_poof` | Poof effect when stomping enemies | Color: #FFFFFF, Size: 8-12px, Duration: 0.4s |

## Animation Specifications
### Leaf Character
- **Idle:** 4 frames, 6 FPS
- **Run:** 6 frames, 12 FPS
- **Jump:** Single frame (triggered on jump start)
- **Double Jump:** Single frame (triggered on second jump)
- **Fall:** Single frame (triggered when descending)

### Enemies
- **Spider Walk:** 4 frames, 8 FPS
- **Beetle Walk:** 4 frames, 8 FPS
- **Death:** 3 frames, 12 FPS (non-looping)

## File Size Estimates
- **Total Sprites:** ~500KB
- **Total Tilesets:** ~200KB
- **Total Audio:** ~1.2MB
- **Total UI:** ~50KB
- **Grand Total:** ~1.95MB (under 2MB limit)

## Loading Priorities
1. Core sprites (leaf, acorn)
2. Basic tilesets
3. Enemy sprites
4. Audio files
5. UI assets
6. Particle effects