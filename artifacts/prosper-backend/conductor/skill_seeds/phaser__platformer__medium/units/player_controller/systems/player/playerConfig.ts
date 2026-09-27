export interface PlayerBounds {
  left: number;
  right: number;
}

export interface PlayerConfig {
  runSpeed: number;
  acceleration: number;
  drag: number;
  jumpVelocity: number;
  doubleJumpVelocity: number;
  jumpCutMultiplier: number;
  gravity: number;
  coyoteTimeMs: number;
  jumpBufferMs: number;
  bodyWidth: number;
  bodyHeight: number;
  bodyOffsetX: number;
  bodyOffsetY: number;
  scale: number;
  bounds?: PlayerBounds;
  textureKeys: {
    idle: string;
    walkA: string;
    walkB: string;
    jump: string;
  };
}

export const DEFAULT_PLAYER_CONFIG: Readonly<PlayerConfig> = Object.freeze({
  runSpeed: 280,
  acceleration: 2200,
  drag: 2600,
  jumpVelocity: -700,
  doubleJumpVelocity: -640,
  jumpCutMultiplier: 0.45,
  gravity: 1500,
  coyoteTimeMs: 90,
  jumpBufferMs: 120,
  bodyWidth: 64,
  bodyHeight: 96,
  bodyOffsetX: 32,
  bodyOffsetY: 30,
  scale: 0.55,
  textureKeys: Object.freeze({
    idle: 'player_idle',
    walkA: 'player_walk_a',
    walkB: 'player_walk_b',
    jump: 'player_jump',
  }),
});

function finitePositive(value: unknown, fallback: number, minimum = 0.01): number {
  return typeof value === 'number' && Number.isFinite(value) && value >= minimum
    ? value
    : fallback;
}

function finiteNonNegative(value: unknown, fallback: number): number {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0
    ? value
    : fallback;
}

function textureKey(value: unknown, fallback: string): string {
  return typeof value === 'string' && value.trim().length > 0 ? value.trim() : fallback;
}

export function createPlayerConfig(
  overrides: Partial<PlayerConfig> = {},
): PlayerConfig {
  const base = DEFAULT_PLAYER_CONFIG;
  const rawBounds = overrides.bounds;
  let bounds: PlayerBounds | undefined;

  if (
    rawBounds &&
    Number.isFinite(rawBounds.left) &&
    Number.isFinite(rawBounds.right) &&
    rawBounds.right > rawBounds.left
  ) {
    bounds = { left: rawBounds.left, right: rawBounds.right };
  }

  const rawTextures = overrides.textureKeys ?? base.textureKeys;

  return {
    runSpeed: finitePositive(overrides.runSpeed, base.runSpeed),
    acceleration: finitePositive(overrides.acceleration, base.acceleration),
    drag: finitePositive(overrides.drag, base.drag),
    jumpVelocity: finitePositive(
      Math.abs(overrides.jumpVelocity ?? base.jumpVelocity),
      Math.abs(base.jumpVelocity),
    ) * -1,
    doubleJumpVelocity: finitePositive(
      Math.abs(overrides.doubleJumpVelocity ?? base.doubleJumpVelocity),
      Math.abs(base.doubleJumpVelocity),
    ) * -1,
    jumpCutMultiplier:
      typeof overrides.jumpCutMultiplier === 'number' &&
      Number.isFinite(overrides.jumpCutMultiplier)
        ? Math.min(1, Math.max(0, overrides.jumpCutMultiplier))
        : base.jumpCutMultiplier,
    gravity: finitePositive(overrides.gravity, base.gravity),
    coyoteTimeMs: finiteNonNegative(overrides.coyoteTimeMs, base.coyoteTimeMs),
    jumpBufferMs: finiteNonNegative(overrides.jumpBufferMs, base.jumpBufferMs),
    bodyWidth: finitePositive(overrides.bodyWidth, base.bodyWidth),
    bodyHeight: finitePositive(overrides.bodyHeight, base.bodyHeight),
    bodyOffsetX: finiteNonNegative(overrides.bodyOffsetX, base.bodyOffsetX),
    bodyOffsetY: finiteNonNegative(overrides.bodyOffsetY, base.bodyOffsetY),
    scale: finitePositive(overrides.scale, base.scale),
    bounds,
    textureKeys: {
      idle: textureKey(rawTextures.idle, base.textureKeys.idle),
      walkA: textureKey(rawTextures.walkA, base.textureKeys.walkA),
      walkB: textureKey(rawTextures.walkB, base.textureKeys.walkB),
      jump: textureKey(rawTextures.jump, base.textureKeys.jump),
    },
  };
}