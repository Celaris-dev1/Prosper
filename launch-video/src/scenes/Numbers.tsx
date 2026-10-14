import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {mono, sans, serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {stats} from '../stats';

export const Numbers = () => {
  const frame = useCurrentFrame();
  const out = lin(frame, 206, 34, 1, 0);
  const headline = ramp(frame, 0, 26);
  const counterIn = ramp(frame, 40, 24);
  const line = ramp(frame, 150, 30);

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: out}}>
      <div
        style={{
          fontFamily: serif,
          fontStyle: 'italic',
          fontWeight: 400,
          fontSize: 180,
          lineHeight: 1,
          color: colors.text,
          opacity: headline,
          transform: `translateY(${(1 - headline) * 14}px)`,
        }}
      >
        {stats.builds} builds.
      </div>

      <div style={{marginTop: 64, display: 'flex', gap: 140, opacity: counterIn}}>
        {[
          {v: stats.phaserPass, label: '2D games', wip: false},
          {v: stats.threePass, label: '3D games', wip: true},
        ].map((it) => (
          <div key={it.label} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6}}>
            <span style={{fontFamily: sans, fontSize: 190, fontWeight: 600, lineHeight: 1, color: colors.pass, fontVariantNumeric: 'tabular-nums'}}>
              {Math.round(interpolate(frame, [60, 140], [0, it.v], CLAMP))}%
            </span>
            <span style={{fontFamily: mono, fontSize: 34, letterSpacing: '0.12em', color: colors.text2}}>{it.label} play</span>
            <span style={{fontFamily: mono, fontSize: 24, letterSpacing: '0.16em', color: colors.amber, border: `1px solid ${colors.amber}`, borderRadius: 6, padding: '4px 12px', visibility: it.wip ? 'visible' : 'hidden'}}>WORK IN PROGRESS</span>
          </div>
        ))}
      </div>

      <div
        style={{
          marginTop: 80,
          fontFamily: serif,
          fontStyle: 'italic',
          fontSize: 58,
          color: colors.text2,
          opacity: line,
          transform: `translateY(${(1 - line) * 12}px)`,
        }}
      >
        Every one played by a machine before you see it.
      </div>
    </AbsoluteFill>
  );
};
