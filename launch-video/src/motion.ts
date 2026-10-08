import {Easing, interpolate} from 'remotion';

export const CLAMP = {
  extrapolateLeft: 'clamp' as const,
  extrapolateRight: 'clamp' as const,
};

// Eased 0..1 (or from..to) ramp between two frames. Ease-out, no overshoot.
export const ramp = (frame: number, start: number, dur: number, from = 0, to = 1) =>
  interpolate(frame, [start, start + dur], [from, to], {
    ...CLAMP,
    easing: Easing.out(Easing.cubic),
  });

// Linear ramp.
export const lin = (frame: number, start: number, dur: number, from = 0, to = 1) =>
  interpolate(frame, [start, start + dur], [from, to], CLAMP);
