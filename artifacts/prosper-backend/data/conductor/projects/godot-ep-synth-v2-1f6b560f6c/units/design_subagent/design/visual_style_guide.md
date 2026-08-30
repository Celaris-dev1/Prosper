# Visual Style Guide - Godot Ep Synth V2

## Color Palette
All colors use sRGB values (0-255) unless specified otherwise.

### Primary Colors
- **Player Ship**: `#4A6BFF` (Blue-70)
- **Player Shield**: `#789DFF` (Light Blue-120)
- **Player Engine Trail**: `#FFFFFF` (White) with 50% opacity

### Enemy Colors
- **Basic Enemy**: `#FF4A4A` (Red-70)
- **Fast Enemy**: `#FF7F27` (Orange-100)
- **Tank Enemy**: `#8B4513` (Brown-50)
- **Ranged Enemy**: `#9B59B6` (Purple-100)
- **Boss**: `#E74C3C` (Dark Red-150) with `#F39C12` (Gold) accents

### Environment
- **Background**: `#0A0A1A` (Dark Blue-10) - Deep space
- **Nebula Effects**: Gradient from `#3A1A78` to `#7B2CBF` (Purple range)
- **Stars**: `#FFFFFF` (White) at 30% opacity, twinkling

### UI
- **Health Bar (Player)**: `#4AFF4A` (Green-200) to `#FF4A4A` (Red-200) gradient
- **Health Bar (Enemies)**: `#FF4A4A` (Red-200)
- **Score Text**: `#FFFF00` (Yellow-255)
- **Wave Counter**: `#FFFFFF` (White-255)
- **UI Background**: `#1A1A2E` (Dark Blue-20) with 80% opacity
- **Buttons**: `#3A506B` (Blue-50) with `#5BC0BE` (Teal-150) hover

### Pickups
- **Health**: `#4AFF4A` (Green-200) with pulsing animation
- **Damage**: `#FF4A4A` (Red-200)
- **Speed**: `#4A6BFF` (Blue-200)
- **Fire Rate**: `#F39C12` (Gold-150)

### Effects
- **Player Shot**: `#4A6BFF` (Blue-200) with `#FFFFFF` (White) core
- **Enemy Shot**: `#FF4A4A` (Red-200) with `#8B0000` (Dark Red) core
- **Explosion**: `#FF4A4A` (Red) to `#F39C12` (Gold) gradient
- **Hit Flash**: `#FFFFFF` (White) at 80% opacity

## Typography
- **Primary Font**: "Kenney Future" (included in Godot asset library)
- **Secondary Font**: "Kenney Future Narrow" for compact UI elements
- **Title Font**: "Kenney Block" for main menu

### Font Sizes
- **Title**: 72pt
- **Subtitle**: 36pt
- **UI Text**: 24pt
- **Small Text**: 18pt
- **Score Counter**: 28pt

## Sprite Guidelines

### Player Ship
- **Size**: 32x32 pixels (base)
- **Animation**: Smooth rotation, engine trail particles
- **Hitbox**: Circle with 16px radius (matches `PLAYER_COLLISION_RADIUS`)

### Enemies
- **Basic**: 24x24 pixels, simple geometric shape
- **Fast**: 20x20 pixels, sleek design
- **Tank**: 36x36 pixels, bulky appearance
- **Ranged**: 28x28 pixels, with visible "turret" element
- **Boss**: 128x128 pixels minimum, multi-part sprite

### Particles
- **Engine Trail**: 4-8 particles per frame, 8-16px size, 0.5-1.0s lifetime
- **Explosion**: 16-32 particles, 4-24px size, 0.3-0.8s lifetime
- **Hit Effect**: 4-8 particles, 2-8px size, 0.1-0.3s lifetime

## Animation Standards

### Frame Rates
- **Player**: 60 FPS for all animations
- **Enemies**: 30 FPS for movement, 60 FPS for attacks
- **UI**: 30 FPS for transitions

### Timings
- **Player Blink (i-frames)**: 0.1s on, 0.1s off
- **Enemy Spawn**: 0.5s fade-in animation
- **Pickup Collect**: 0.3s scale and fade
- **Explosion**: 0.8s total duration

## Lighting
- **Ambient**: `#1A1A2E` (matches UI background)
- **Directional Light**: Disabled (space environment)
- **Point Lights**:
  - Player engine: `#4A6BFF` (Blue), 100px radius, 0.5 energy
  - Explosions: `#FF4A4A` (Red), 200px radius, 1.0 energy, 0.3s lifetime
  - Pickups: `#FFFF00` (Yellow), 80px radius, 0.3 energy, pulsing

## Camera
- **Zoom**: 0.5x (shows 2x more area)
- **Movement**: Smooth follow with 0.2s lag
- **Shake**: On player hit (5px, 0.1s) and explosions (10px, 0.2s)

## Accessibility Considerations
- All colors meet WCAG AA contrast ratios (4.5:1 minimum)
- Critical UI elements have outline alternatives for colorblind modes
- All text has drop shadows for readability against any background
- Screen shake can be disabled in options
- Flashing effects limited to 3 flashes per second maximum