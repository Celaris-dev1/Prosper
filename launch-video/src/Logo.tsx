import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {colors} from './theme';

// A 7x7 pixel play button. The tip pixel is "pass" green: the game plays.
const ROWS = ['1......', '111....', '11111..', '1111111', '11111..', '111....', '1......'];
const cells: {x: number; y: number; i: number}[] = [];
ROWS.forEach((row, y) =>
  row.split('').forEach((c, x) => {
    if (c === '1') cells.push({x, y, i: cells.length});
  }),
);

// Deterministic scatter so every render is identical.
const rand = (n: number) => {
  const s = Math.sin(n * 12.9898) * 43758.5453;
  return s - Math.floor(s);
};

export const markSize = (cell: number) => 7 * cell + 6 * Math.round(cell / 5);

// Blocks fly in from scattered positions starting at `start` (frames).
export const Mark = ({cell = 20, start = 0, glow = 1}: {cell?: number; start?: number; glow?: number}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const gap = Math.round(cell / 5);
  const size = markSize(cell);
  const settled = spring({frame: frame - start - 22, fps, config: {damping: 200}});
  return (
    <div
      style={{
        position: 'relative',
        width: size,
        height: size,
        flexShrink: 0,
        filter: `drop-shadow(0 0 ${(24 + settled * 20) * glow}px rgba(110,134,255,${(0.25 + settled * 0.3) * glow}))`,
      }}
    >
      {cells.map(({x, y, i}) => {
        const t = spring({frame: frame - start - i * 1.2, fps, config: {damping: 16, mass: 0.6}});
        const sx = (rand(i + 1) - 0.5) * 900;
        const sy = (rand(i + 7) - 0.5) * 600;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: x * (cell + gap),
              top: y * (cell + gap),
              width: cell,
              height: cell,
              borderRadius: cell / 5,
              background: x === 6 ? colors.pass : colors.accent,
              opacity: Math.min(1, t * 1.5),
              transform: `translate(${sx * (1 - t)}px, ${sy * (1 - t)}px) rotate(${(1 - t) * 90}deg)`,
            }}
          />
        );
      })}
    </div>
  );
};
