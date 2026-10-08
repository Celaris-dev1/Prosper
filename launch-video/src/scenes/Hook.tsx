import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';

const LINE1 = 'Describe a game.';
const LINE2 = 'Prosper builds it.';

export const Hook = () => {
  const frame = useCurrentFrame();
  const chars = Math.floor(interpolate(frame, [6, 60], [0, LINE1.length], CLAMP));
  const blink = Math.floor(frame / 15) % 2 === 0;
  const line2 = ramp(frame, 66, 24);
  const out = lin(frame, 109, 16, 1, 0);

  return (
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
  );
};
