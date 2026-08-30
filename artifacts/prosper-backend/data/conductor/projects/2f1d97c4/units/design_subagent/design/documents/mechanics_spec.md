# Leaf Runner - Mechanics Specification

## Core Game Loop
1. **Initialization**
   - Load assets
   - Create game world
   - Spawn player at (100, 400)
   - Initialize score to 0
   - Set initial scroll speed

2. **Main Loop (60 FPS)**
   - Process input
   - Update player physics
   - Update enemies
   - Check collisions
   - Update camera
   - Render frame

## Player Mechanics

### Movement
```typescript
interface PlayerMovement {
  velocity: { x: number; y: number };
  acceleration: number;
  maxSpeed: number;
  jumpForce: number;
  doubleJumpForce: number;
  gravity: number;
  terminalVelocity: number;
}
```

**Constants:**
- `acceleration = 1200`
- `maxSpeed = 200`
- `jumpForce = -450`
- `doubleJumpForce = -400`
- `gravity = 800`
- `terminalVelocity = 400`

**State Machine:**
```
IDLE <-> RUN (horizontal input)
   |
   v
JUMP (jump input + !grounded) -> DOUBLE_JUMP (jump input + !grounded + hasDoubleJump)
   |
   v
FALL (!jumpInput + velocity.y > 0)
```

### Jump Mechanics
1. **Grounded Jump:**
   - On jump input while `grounded = true`:
     - Set `velocity.y = jumpForce`
     - Set `grounded = false`
     - Set `hasDoubleJump = true`
     - Play jump animation
     - Play jump sound

2. **Double Jump:**
   - On jump input while `!grounded && hasDoubleJump`:
     - Set `velocity.y = doubleJumpForce`
     - Set `hasDoubleJump = false`
     - Play double jump animation
     - Play double jump sound

3. **Variable Jump Height:**
   - If jump button released early (before peak):
     - Multiply `velocity.y` by 0.5

### Collision
**Player-Platform:**
- Check for overlap between player hitbox and platform
- If overlapping from above:
  - Set `velocity.y = 0`
  - Set `grounded = true`
  - Set player y position to platform top - player height
  - Set `hasDoubleJump = true`

**Player-Enemy:**
- If player's bottom overlaps enemy's top:
  - Apply stomp:
    - Set `velocity.y = jumpForce * 0.8` (bounce)
    - Destroy enemy
    - Add 20 points to score
    - Play stomp sound
    - Spawn enemy poof particles
- Else if player overlaps enemy:
  - Player takes damage (lose 1 health)
  - Play death sound
  - Respawn after 1 second

**Player-Collectible:**
- On overlap with acorn:
  - Destroy acorn
  - Add points to score (10 for regular, 50 for glowing)
  - Play collect sound
  - Spawn sparkle particles
  - Reset combo timer

## Enemy Mechanics

### Spider
```typescript
interface Spider {
  type: "spider";
  health: 1;
  speed: 100;
  patrolRange: number;
  direction: 1 | -1;
  behavior: "patrol";
}
```

**Behavior:**
- Patrol between two points (x, x + patrolRange)
- Change direction when reaching patrol boundaries
- Speed: 100 pixels/second

### Beetle
```typescript
interface Beetle {
  type: "beetle";
  health: 1;
  speed: 80;
  patrolRange: number;
  direction: 1 | -1;
  behavior: "patrol";
}
```

**Behavior:**
- Patrol between two points (x, x + patrolRange)
- Change direction when reaching patrol boundaries
- Speed: 80 pixels/second
- Can be stomped (same as spider)

## Scoring System

### Points
| Action | Points | Notes |
|--------|--------|-------|
| Regular Acorn | +10 | Base value |
| Glowing Acorn | +50 | Special value |
| Enemy Stomp | +20 | Bonus for skill |
| Combo Multiplier | ×1.5 | After 3+ consecutive acorns |

### Combo System
- **Activation:** Collect 3+ acorns within 3 seconds
- **Effect:** All subsequent acorns worth ×1.5 points
- **Reset:** After 3 seconds without collecting an acorn
- **Visual:** Combo counter appears above score

## Camera System
- **Type:** Follow camera
- **Target:** Player
- **Deadzone:** 100px horizontal, 50px vertical
- **Lerp:** 0.1 (smooth follow)
- **Bounds:** None (infinite runner)

## Level Generation
1. **Segment-Based:**
   - Each segment is 5000px long
   - Segments are concatenated as player progresses
   - Old segments are destroyed when off-screen

2. **Procedural Rules:**
   - Randomly select from level templates
   - Ensure platform spacing meets validation rules
   - Scale difficulty based on score

3. **Difficulty Scaling:**
   - Every 1000 points:
     - Scroll speed += 10%
     - Enemy density += 5%
     - Platform spacing += 2%

## Physics
- **Gravity:** 800 pixels/second² (applied to all entities)
- **Terminal Velocity:** 400 pixels/second (downward only)
- **Friction:**
  - Ground: 0.8 (horizontal deceleration)
  - Air: 0.98 (minimal air control)

## Input Handling
- **Keyboard:**
  - Left/Right Arrows: Horizontal movement
  - Space/Up Arrow: Jump
- **Touch:**
  - Left side of screen: Move left
  - Right side of screen: Move right
  - Tap anywhere: Jump
- **Gamepad:**
  - Left Stick: Movement
  - A Button: Jump

## Save System
- **Local Storage:**
  - High score
  - Settings (volume, controls)
- **No Cloud Saves:** (Scope limitation)

## Accessibility
- **Visual:**
  - Colorblind-friendly palettes
  - High contrast mode option
- **Audio:**
  - Volume sliders for music/SFX
  - Visual cues for important sounds
- **Controls:**
  - Remappable keys
  - Button size options for touch