import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';

const STILLS = ['footage/stills/neon-racer-3d.jpg', 'footage/stills/meadow-platformer-3d.jpg', 'footage/stills/neon-arena-3d.jpg'];
const LINE1 = 'Describe a game.';
const LINE2 = 'Prosper builds it.';

export const Hook = () => {
  const frame = useCurrentFrame();
  const chars = Math.floor(interpolate(frame, [6, 60], [0, LINE1.length], CLAMP));
  const blink = Math.floor(frame / 15) % 2 === 0;
  const line2 = ramp(frame, 66, 24);
  const out = lin(frame, 109, 16, 1, 0);

  // Real games flicker behind the typed line, dim and soft, then settle on the third as the payoff line lands.
  const idx = Math.min(2, Math.floor(frame / 40));
  const local = frame - idx * 40;
  const reveal = lin(frame, 66, 40, 0.22, 0.5);
  const flick = idx === 2 ? reveal : lin(local, 0, 6, 0, 0.26) * lin(local, 32, 8, 1, 0.6);
  const blur = idx === 2 ? lin(frame, 66, 40, 10, 3) : 12;

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: flick * out}}>
        <Img
          src={staticFile(STILLS[idx])}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            filter: `blur(${blur}px) saturate(1.15)`,
            transform: `scale(${1.08 + local * 0.0012})`,
          }}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at center, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0.78) 70%, #000 100%)'}} />
    <AbsoluteFill
      style={{
        alignItems: 'center',
        justifyContent: 'center',
        opacity: out,
        transform: `scale(${interpolate(frame, [0, 120], [1, 1.06])})`,
        filter: `blur(${(1 - out) * 8}px)`,
        fontFamily: serif,
        fontStyle: 'italic',
        fontWeight: 400,
        fontSize: 110,
        lineHeight: 1.1,
        textAlign: 'center',
      }}
    >
      <div style={{color: colors.text, whiteSpace: 'pre'}}>
        {LINE1.slice(0, chars)}
        <span
          style={{
            display: 'inline-block',
            width: 6,
            height: '0.78em',
            marginLeft: 8,
            verticalAlign: 'baseline',
            background: colors.text,
            opacity: blink ? 1 : 0,
          }}
        />
      </div>
      <div
        style={{
          color: colors.accentHi,
          opacity: line2,
          filter: `blur(${(1 - line2) * 10}px)`,
          transform: `translateY(${(1 - line2) * 18}px)`,
        }}
      >
        {LINE2}
      </div>
    </AbsoluteFill>
    </AbsoluteFill>
  );
};
