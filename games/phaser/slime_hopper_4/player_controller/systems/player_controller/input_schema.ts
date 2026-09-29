// Input schema: canonical action names produced from keyboard, gamepad,
// and touch. The controller consumes Actions, never raw device state.

export interface Actions {
  left: boolean;
  right: boolean;
  jumpDown: boolean;      // jump held this frame
  jumpPressed: boolean;   // jump went down this frame (edge)
}

export const ACTION_KEYS = ['left', 'right', 'jumpDown', 'jumpPressed'] as const;
export type ActionKey = (typeof ACTION_KEYS)[number];

export const KEYMAP = {
  left: ['LEFT', 'A'],
  right: ['RIGHT', 'D'],
  jump: ['UP', 'W', 'SPACE'],
} as const;

// Gamepad buttons (standard mapping) per action.
export const PADMAP = {
  left: [14],
  right: [15],
  jump: [0, 1],
} as const;

export function emptyActions(): Actions {
  return { left: false, right: false, jumpDown: false, jumpPressed: false };
}

// Validates that a raw action object has the expected shape and boolean
// fields — guards against malformed external input (e.g. injected events).
export function isValidActions(value: unknown): value is Actions {
  if (typeof value !== 'object' || value === null) return false;
  const v = value as Record<string, unknown>;
  return ACTION_KEYS.every((k) => typeof v[k] === 'boolean');
}