// Player Controller — tuning constants. Single source of truth for the
// slime avatar's movement feel. Values match the proven Coin Runner template.

export const PLAYER = {
  SCALE: 0.55,
  RUN_SPEED: 280,
  ACCEL: 2200,
  DRAG: 2600,
  JUMP_VELOCITY: -700,
  JUMP_CUT: 0.45,          // fraction of upward velocity kept on early release
  COYOTE_MS: 90,           // grace period to jump after leaving a ledge
  JUMP_BUFFER_MS: 120,     // jump pressed slightly before landing still counts
  STOMP_BOUNCE: -480,
  HURT_KNOCKBACK_X: 260,
  HURT_KNOCKBACK_Y: -380,
  INVULNERABLE_MS: 1500,
  HURT_STUN_MS: 350,
  START_LIVES: 3,
  BODY_WIDTH: 64,
  BODY_HEIGHT: 96,
  BODY_OFFSET_X: 32,
  BODY_OFFSET_Y: 30,
  MAX_FALL_SPEED: 1200,
  WALK_ANIM_THRESHOLD: 20,
} as const;

// Events emitted on the controller's EventEmitter (and mirrored to the
// scene's events bus). Consumers (HUD, audio, collectibles) subscribe to these.
export const PLAYER_EVENTS = {
  JUMP: 'player:jump',
  LAND: 'player:land',
  DIE: 'player:die',
  HURT: 'player:hurt',
  COLLECT: 'player:collect',
  STOMP: 'player:stomp',
} as const;

export const DEPTH = {
  PLAYER: 10,
} as const;