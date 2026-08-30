# Visual Style Guide - Godot Ep Synth V2

## 1. Color Palette
All colors use sRGB values (0-255) unless noted otherwise.

### Primary Colors
- **Player Ship**: `#4A6BFF` (Blue-70)
- **Player Shield**: `#789DFF` (Light Blue-120)
- **Player Engine Trail**: `#FFFFFF` (White) with 50% opacity

### Enemy Colors
- **Basic Enemy**: `#FF4A4A` (Red-70)
- **Fast Enemy**: `#FF6B4A` (Orange-100)
- **Tank Enemy**: `#8B4AFF` (Purple-120)
- **Sniper Enemy**: `#4AFF8B` (Green-120)
- **Boss**: `#FF4AFF` (Magenta-150)

### Environment
- **Background**: `#0A0A1A` (Dark Blue-10) - Deep space
- **Nebula (Primary)**: `#2A1A4A` (Purple-30) with 30% opacity
- **Nebula (Secondary)**: `#1A3A4A` (Teal-30) with 20% opacity
- **Stars**: `#FFFFFF` (White) with random opacity (20-80%)

### UI
- **Health Bar (Full)**: `#4AFF4A` (Green-200)
- **Health Bar (Warning)**: `#FF4A4A` (Red-200) below 30%
- **Score Text**: `#FFFFFF` (White)
- **Wave Counter**: `#FFD700` (Gold)
- **Upgrade Available**: `#00FF00` (Bright Green) pulse effect

### Pickups
- **Health**: `#FF4A4A` (Red-200) with white cross symbol
- **Speed**: `#4AFFFF` (Cyan-200) with speed lines
- **Damage**: `#FF4A4A` (Red-200) with explosion icon
- **Fire Rate**: `#FFFF4A` (Yellow-200) with rapid-fire icon
- **Shot Speed**: `#4AFF4A` (Green-200) with arrow icon

### Effects
- **Explosion (Core)**: `#FF4A4A` (Red-255) to `#FF8B4A` (Orange-200)
- **Explosion (Outline)**: `#FFFFFF` (White) at 50% opacity
- **Hit Flash**: `#FFFFFF` (White) at 80% opacity
- **Screen Damage**: `#FF0000` (Red) at 20% opacity overlay

## 2. Typography
- **Primary Font**: "Monospace" (built-in Godot font)
- **Secondary Font**: "Sans" (built-in Godot font)
- **Title Font**: Custom pixel font (16px grid)
- **UI Scale**: All text scales with viewport (use Container nodes)

### Text Sizes
- **Title**: 48px
- **Subtitle**: 24px
- **HUD Elements**: 16px
- **Score**: 18px
- **Wave Counter**: 20px
- **Upgrade Notifications**: 14px

### Text Colors
- **Primary**: `#FFFFFF` (White)
- **Secondary**: `#B0B0B0` (Light Gray)
- **Disabled**: `#505050` (Dark Gray)
- **Highlight**: `#FFFF00` (Yellow)

## 3. Sprite Guidelines

### Resolution
- **Base Resolution**: 64x64 pixels for all entities
- **Scale**: 2x for high-DPI displays (128x128)
- **Format**: PNG with transparency

### Player Ship
- **Dimensions**: 32x32 pixels (centered)
- **Animation Frames**:
  - Idle: 1 frame
  - Thrust: 3 frames (engine glow animation)
  - Hit: 2 frames (white flash)
- **Pivot Point**: Center

### Enemies
- **Dimensions**: 24x24 pixels (centered)
- **Animation Frames**:
  - Basic: 2 frames (pulse)
  - Fast: 4 frames (dashing effect)
  - Tank: 1 frame (static, heavy)
  - Sniper: 3 frames (charging effect)
- **Pivot Point**: Center

### Boss
- **Dimensions**: 64x64 pixels
- **Animation Frames**:
  - Idle: 4 frames (floating)
  - Attack: 6 frames (charging)
  - Hit: 3 frames (damage)
  - Death: 8 frames (explosion sequence)
- **Pivot Point**: Center

### Pickups
- **Dimensions**: 16x16 pixels
- **Animation**: 4-frame spin (360 degrees)
- **Pivot Point**: Center

## 4. Particle Effects

### Explosion
- **Particles**: 20-30
- **Lifetime**: 0.5-1.0 seconds
- **Colors**: Red to Orange gradient
- **Size**: 4-12 pixels
- **Velocity**: 100-300 pixels/second outward
- **Gravity**: 0 (space environment)

### Engine Trail
- **Particles**: 5-10 per second
- **Lifetime**: 0.3-0.8 seconds
- **Colors**: White to Light Blue
- **Size**: 2-6 pixels
- **Velocity**: 50-150 pixels/second backward
- **Fade Out**: Yes

### Hit Effect
- **Particles**: 5-8
- **Lifetime**: 0.2 seconds
- **Colors**: White
- **Size**: 3-5 pixels
- **Velocity**: 50-100 pixels/second outward

## 5. UI Layout

### HUD
- **Position**: Top-left corner
- **Health Bar**:
  - Width: 200px
  - Height: 20px
  - Background: `#202020` (Dark Gray) at 50% opacity
  - Border: 1px `#FFFFFF` (White)
- **Score**: Top-right corner
- **Wave Counter**: Center-top
- **Upgrade Notifications**: Bottom-center, fade in/out over 2 seconds

### Main Menu
- **Background**: Nebula gradient
- **Title**: Center, 50% from top
- **Buttons**:
  - Width: 200px
  - Height: 50px
  - Padding: 20px between buttons
  - Colors:
    - Normal: `#4A6BFF` (Blue) with `#FFFFFF` text
    - Hover: `#789DFF` (Light Blue) with `#FFFFFF` text
    - Pressed: `#2A4AFF` (Dark Blue) with `#FFFFFF` text

### Pause Menu
- **Overlay**: `#000000` (Black) at 70% opacity
- **Buttons**: Same as main menu

## 6. Animation Standards

### Frame Rates
- **Gameplay**: 60 FPS
- **UI Animations**: 30 FPS
- **Particle Systems**: 60 FPS

### Timing
- **Button Hover**: 0.1s fade
- **Button Press**: 0.05s scale down to 95%
- **Health Bar**: Instant update
- **Score Update**: 0.2s fade in
- **Wave Transition**: 1.0s fade out/in

### Easing
- **UI**: Ease Out (0.5)
- **Gameplay**: Linear (particles, movement)
- **Damage Flash**: Ease Out (0.8)

## 7. Accessibility Considerations
- **Color Blind Modes**:
  - Deuteranopia: Replace red/green with blue/orange
  - Protanopia: Replace red/green with blue/yellow
  - Tritanopia: Replace blue/yellow with red/green
- **High Contrast Mode**: Increase all UI element opacity to 100%
- **Screen Reader Support**: All UI elements have descriptive labels
- **Minimum UI Scale**: 125% supported without layout breakage

## 8. Performance Guidelines
- **Maximum Particles**: 200 on screen at once
- **Maximum Sprites**: 1000 on screen at once
- **Texture Atlas**: All sprites combined into single atlas for batching
- **Lighting**: No dynamic lights (pre-baked for performance)
- **Shaders**: Minimal usage, only for critical effects

## 9. File Naming Conventions
- **Sprites**: `entity_type_state_frame.png` (e.g., `player_idle_0.png`)
- **Scenes**: `entity_type.tscn` (e.g., `player.tscn`)
- **Scripts**: `entity_type.gd` (e.g., `player.gd`)
- **Materials**: `material_type_usage.tres` (e.g., `particle_explosion.tres`)

## 10. Validation Checklist
- [ ] All colors match the palette
- [ ] All sprites are the correct resolution
- [ ] All animations play at the correct frame rate
- [ ] All UI elements are properly aligned
- [ ] All text is legible at all scales
- [ ] All particle effects are within performance limits
- [ ] All accessibility modes are functional
- [ ] All assets are properly named