# Visual Style Guide - Godot Ep Synth V2

## Color Palette
- **Primary Background**: `#0a0a1a` (Deep space blue)
- **Secondary Background**: `#1a1a3a` (Nebula purple)
- **Player Ship**: `#00ffaa` (Cyan/teal)
- **Player Engine Trail**: `#00aaff` (Light blue)
- **Enemy Ships**: `#ff4444` (Red)
- **Enemy Projectiles**: `#ff6600` (Orange)
- **Player Projectiles**: `#00ffaa` (Cyan)
- **Pickups**: `#ffff00` (Yellow)
- **Boss**: `#aa00ff` (Purple)
- **UI Background**: `#1a1a1a80` (Semi-transparent dark)
- **UI Text**: `#ffffff` (White)
- **UI Accent**: `#00ffaa` (Cyan)
- **Health Bar (Full)**: `#00ff00` (Green)
- **Health Bar (Low)**: `#ff0000` (Red)
- **Wave Counter**: `#ffff00` (Yellow)

## Typography
- **Font**: `Monospace` (Godot's default monospace)
- **UI Scale**: 1.2x for better readability
- **Score Font Size**: 24px
- **Wave Counter Font Size**: 32px
- **Health Bar Font Size**: 16px

## Sprite Sizes
- **Player Ship**: 32x32 pixels
- **Enemy Ships**: 24x24 pixels
- **Boss**: 64x64 pixels
- **Projectiles**: 8x8 pixels
- **Pickups**: 16x16 pixels
- **Explosion Particles**: 16x16 to 32x32 pixels

## Animation Standards
- **Player Ship**: Smooth rotation, no animation states
- **Enemy Ships**: Pulsing glow effect (0.5s cycle)
- **Boss**: Rotating outer ring (2s full rotation)
- **Projectiles**: Simple linear movement with trail
- **Pickups**: Bobbing up/down (1s cycle)
- **Explosions**: 0.5s particle burst with fade

## Camera Settings
- **Zoom**: 0.5x (shows more of the arena)
- **Drag Margins**: 0.1 (screen edges)
- **Drag Speed**: 5.0
- **Background**: Starfield parallax (2 layers)

## UI Layout
- **Health Bar**: Top-left, horizontal
- **Score**: Top-right
- **Wave Counter**: Center-top
- **Upgrade Notifications**: Bottom-center, temporary (3s)
- **Game Over Screen**: Centered with restart button

## Accessibility Considerations
- All UI elements have minimum size of 24x24 pixels
- Text has high contrast against backgrounds
- Colorblind-friendly: Avoid red-green only indicators
- Screen shake can be disabled in options
- All interactive elements have visual feedback