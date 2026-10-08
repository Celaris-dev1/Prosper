import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {sans, serif} from '../fonts';
import {colors} from '../theme';
import {lin, ramp} from '../motion';

const CHIPS = ['Full source', 'Licensed assets', 'Your keys'];

export const Ownership = () => {
  const frame = useCurrentFrame();
  const out = lin(frame, 130, 20, 1, 0);
  const head = ramp(frame, 0, 28);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: out}}>
      <div
        style={{
          fontFamily: serif,
          fontStyle: 'italic',
          fontSize: 124,
          color: colors.text,
          textAlign: 'center',
          lineHeight: 1.1,
          opacity: head,
          transform: `translateY(${(1 - head) * 14}px)`,
        }}
      >
        Full source. Licensed assets. Your keys.
      </div>
      <div style={{marginTop: 80, display: 'flex', gap: 28}}>
        {CHIPS.map((chip, i) => {
          const p = ramp(frame, 50 + i * 14, 20);
          return (
            <div
              key={chip}
              style={{
                padding: '22px 40px',
                borderRadius: 999,
                background: colors.raised,
                border: `1px solid ${colors.lineStrong}`,
                fontFamily: sans,
                fontWeight: 500,
                fontSize: 36,
                color: colors.text,
                opacity: p,
                transform: `translateY(${(1 - p) * 16}px)`,
              }}
            >
              {chip}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
