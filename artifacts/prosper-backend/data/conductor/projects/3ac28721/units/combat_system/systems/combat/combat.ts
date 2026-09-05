import * as Phaser from 'phaser';

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
export const DAMAGE_VALUES = {
  spike: 1,
  lava: 2,
  enemy: 1,
  fall: 3
} as const;

export const HAZARD_WHITELIST = ['spike', 'lava', 'enemy', 'fall'] as const;

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------
export interface HazardDefinition {
  type: string;
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface CombatConfig {
  player: Phaser.GameObjects.Rectangle;
  onDamage: (damage: number) => void;
}

// ---------------------------------------------------------------------------
// Validation
// ---------------------------------------------------------------------------
export function validateHazardDefinition(def: HazardDefinition): boolean {
  if (!def || typeof def !== 'object') return false;
  if (!HAZARD_WHITELIST.includes(def.type as any)) return false;
  if (typeof def.x !== 'number' || typeof def.y !== 'number') return false;
  if (typeof def.width !== 'number' || typeof def.height !== 'number') return false;
  if (def.width <= 0 || def.height <= 0) return false;
  return true;
}

// ---------------------------------------------------------------------------
// Collision detection (AABB)
// ---------------------------------------------------------------------------
export function checkCollision(
  a: { x: number; y: number; width: number; height: number },
  b: { x: number; y: number; width: number; height: number }
): boolean {
  return (
    a.x < b.x + b.width &&
    a.x + a.width > b.x &&
    a.y < b.y + b.height &&
    a.y + a.height > b.y
  );
}

// ---------------------------------------------------------------------------
// Damage application with invulnerability handling
// ---------------------------------------------------------------------------
export function applyDamage(
  player: Phaser.GameObjects.Rectangle,
  damage: number,
  isInvulnerable: boolean
): number {
  if (isInvulnerable) {
    console.warn('Damage ignored: player is invulnerable');
    return 0;
  }
  return damage;
}

// ---------------------------------------------------------------------------
// Rate limiter (token bucket)
// ---------------------------------------------------------------------------
class RateLimiter {
  private tokens: number;
  private lastRefill: number;
  private capacity: number;
  private refillRate: number; // tokens per second

  constructor(capacity: number, refillRate: number) {
    this.capacity = capacity;
    this.refillRate = refillRate;
    this.tokens = capacity;
    this.lastRefill = Date.now();
  }

  private refill() {
    const now = Date.now();
    const elapsed = (now - this.lastRefill) / 1000;
    this.tokens = Math.min(this.capacity, this.tokens + elapsed * this.refillRate);
    this.lastRefill = now;
  }

  tryAcquire(): boolean {
    this.refill();
    if (this.tokens >= 1) {
      this.tokens -= 1;
      return true;
    }
    return false;
  }
}

// ---------------------------------------------------------------------------
// API client with auth and rate limiting
// ---------------------------------------------------------------------------
const apiRateLimiter = new RateLimiter(10, 2); // 10 burst, 2 per second

async function reportDamage(payload: object): Promise<void> {
  if (!apiRateLimiter.tryAcquire()) {
    console.warn('Rate limit exceeded; damage report skipped');
    return;
  }

  const token = localStorage.getItem('auth_token');
  if (!token) {
    console.warn('No auth token; damage report skipped');
    return;
  }

  const baseUrl = window.API_BASE_URL || 'http://localhost:8000';
  try {
    await fetch(`${baseUrl}/api/damage`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(payload)
    });
  } catch (err) {
    console.error('Failed to report damage:', err);
  }
}

// ---------------------------------------------------------------------------
// Combat Manager
// ---------------------------------------------------------------------------
export class CombatManager {
  private scene: Phaser.Scene;
  private config: CombatConfig;
  private hazards: HazardDefinition[] = [];
  private isInvulnerable: boolean = false;
  private invulnerableTimer: Phaser.Time.TimerEvent | null = null;

  constructor(scene: Phaser.Scene, config: CombatConfig) {
    this.scene = scene;
    this.config = config;
  }

  spawnHazard(def: HazardDefinition): boolean {
    if (!validateHazardDefinition(def)) {
      console.warn('Invalid hazard definition rejected:', def);
      return false;
    }
    this.hazards.push(def);
    return true;
  }

  update(time: number, delta: number) {
    // Spawn hazards from a predefined pattern (for demo)
    if (Math.random() < 0.01) {
      this.spawnHazard({
        type: 'spike',
        x: Math.random() * 800,
        y: 500,
        width: 20,
        height: 20
      });
    }

    // Check collisions
    const player = this.config.player;
    const playerBox = {
      x: player.x - player.width / 2,
      y: player.y - player.height / 2,
      width: player.width,
      height: player.height
    };

    for (const hazard of this.hazards) {
      const hazardBox = {
        x: hazard.x,
        y: hazard.y,
        width: hazard.width,
        height: hazard.height
      };

      if (checkCollision(playerBox, hazardBox)) {
        const damage = DAMAGE_VALUES[hazard.type as keyof typeof DAMAGE_VALUES] || 0;
        const applied = applyDamage(player, damage, this.isInvulnerable);
        if (applied > 0) {
          this.config.onDamage(applied);
          this.setInvulnerable(1000); // 1 second invulnerability
          reportDamage({
            type: hazard.type,
            damage: applied,
            timestamp: Date.now()
          });
        }
        // Remove hazard after collision
        this.hazards = this.hazards.filter(h => h !== hazard);
      }
    }
  }

  private setInvulnerable(duration: number) {
    this.isInvulnerable = true;
    if (this.invulnerableTimer) {
      this.invulnerableTimer.remove();
    }
    this.invulnerableTimer = this.scene.time.delayedCall(duration, () => {
      this.isInvulnerable = false;
    });
  }
}