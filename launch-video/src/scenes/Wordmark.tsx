import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {mono, serif} from '../fonts';
import {colors} from '../theme';
import {lin} from '../motion';

// A 7x7 pixel play button that assembles from scattered blocks, like a game sprite.
const P = ['1......', '111....', '11111..', '1111111', '11111..', '111....', '1......'];
const CELL = 20;
const GAP = 4;
const cells: {x: number; y: number; i: number}[] = [];
P.forEach((row, y) =>
  row.split('').forEach((c, x) => {
    if (c === '1') cells.push({x, y, i: cells.length});
  }),
);

// Deterministic scatter so every render is identical.
const rand = (n: number) => {
  const s = Math.sin(n * 12.9898) * 43758.5453;
  return s - Math.floor(s);
};

const TAGLINE = 'The AI game builder that plays every build.';

export const Wordmark = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const out = lin(frame, 76, 14, 1, 0);

  const markSize = 7 * CELL + 6 * GAP;
  const settled = spring({frame: frame - 22, fps, config: {damping: 200}});
  const textIn = spring({frame: frame - 26, fps, config: {damping: 200}});
  const chars = Math.max(0, Math.floor((frame - 44) * 1.4));
  const sweep = interpolate(frame, [30, 60], [-30, 130], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: out}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 44 * textIn}}>
        <div
          style={{
            position: 'relative',
            width: markSize,
            height: markSize,
            filter: `drop-shadow(0 0 ${24 + settled * 20}px rgba(110,134,255,${0.25 + settled * 0.3}))`,
          }}
        >
          {cells.map(({x, y, i}) => {
            const t = spring({frame: frame - i * 1.2, fps, config: {damping: 16, mass: 0.6}});
            const sx = (rand(i + 1) - 0.5) * 900;
            const sy = (rand(i + 7) - 0.5) * 600;
            return (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  left: x * (CELL + GAP),
                  top: y * (CELL + GAP),
                  width: CELL,
                  height: CELL,
                  borderRadius: 4,
                  background: x === 6 ? colors.pass : colors.accent,
                  opacity: Math.min(1, t * 1.5),
                  transform: `translate(${sx * (1 - t)}px, ${sy * (1 - t)}px) rotate(${(1 - t) * 90}deg)`,
                }}
              />
            );
          })}
        </div>
        <div style={{overflow: 'hidden', maxWidth: 900 * textIn}}>
          <div
            style={{
              fontFamily: serif,
              fontStyle: 'italic',
              fontSize: 190,
              lineHeight: 1,
              color: colors.text,
              whiteSpace: 'nowrap',
              transform: `translateX(${(1 - textIn) * -60}px)`,
              WebkitMaskImage: `linear-gradient(100deg, #000 ${sweep - 30}%, rgba(0,0,0,0.55) ${sweep}%, #000 ${sweep + 30}%)`,
            }}
          >
            Prosper
          </div>
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          top: 540 + markSize / 2 + 70,
          fontFamily: mono,
          fontSize: 34,
          letterSpacing: '0.04em',
          color: colors.text2,
          whiteSpace: 'pre',
        }}
      >
        {TAGLINE.slice(0, chars)}
        <span style={{opacity: chars > 0 && chars < TAGLINE.length + 8 && Math.floor(frame / 8) % 2 === 0 ? 1 : 0, color: colors.accent}}>▍</span>
      </div>
    </AbsoluteFill>
  );
};
