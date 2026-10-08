import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {sans} from '../fonts';
import {colors} from '../theme';
import {lin, ramp} from '../motion';

export const Wordmark = () => {
  const frame = useCurrentFrame();
  const enter = ramp(frame, 0, 30);
  const out = lin(frame, 74, 16, 1, 0);
  const pulse = 0.5 + 0.5 * Math.sin((frame / 30) * Math.PI);
  const glow = 30 + pulse * 36;
  const alpha = 0.35 + pulse * 0.35;
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: enter * out}}>
      <div
        style={{
          fontFamily: sans,
          fontWeight: 500,
          fontSize: 150,
          letterSpacing: '0.3em',
          // trailing letter-spacing would shift the centre; compensate
          marginRight: '-0.3em',
          color: colors.text,
          textTransform: 'uppercase',
          textShadow: `0 0 ${glow}px rgba(110,134,255,${alpha})`,
          transform: `scale(${0.98 + enter * 0.02})`,
        }}
      >
        Prosper
      </div>
    </AbsoluteFill>
  );
};
