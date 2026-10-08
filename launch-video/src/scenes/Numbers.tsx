import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {mono, sans, serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {stats} from '../stats';

const Placeholder = () => (
  <span
    style={{
      marginLeft: 18,
      padding: '6px 12px',
      border: `1px solid ${colors.amber}`,
      borderRadius: 6,
      fontFamily: mono,
      fontSize: 20,
      letterSpacing: '0.14em',
      color: colors.amber,
      verticalAlign: 'middle',
    }}
  >
    PLACEHOLDER
  </span>
);

export const Numbers = () => {
  const frame = useCurrentFrame();
  const out = lin(frame, 206, 34, 1, 0);
  const headline = ramp(frame, 0, 26);
  const counterIn = ramp(frame, 40, 24);
  const counter = stats.passed === null
    ? '—'
    : String(Math.round(interpolate(frame, [70, 150], [0, stats.passed], CLAMP)));
  const line = ramp(frame, 150, 30);
  const median = ramp(frame, 96, 24);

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

      <div
        style={{
          marginTop: 56,
          display: 'flex',
          alignItems: 'baseline',
          gap: 24,
          opacity: counterIn,
          fontFamily: sans,
        }}
      >
        {stats.passed === null ? (
          <span style={{fontFamily: serif, fontStyle: 'italic', fontSize: 150, lineHeight: 1, color: colors.text2}}>—</span>
        ) : (
          <span style={{fontFamily: sans, fontSize: 150, fontWeight: 600, lineHeight: 1, color: colors.pass, fontVariantNumeric: 'tabular-nums'}}>
            {counter}
          </span>
        )}
        <span style={{fontSize: 56, fontWeight: 400, color: colors.text2}}>passed</span>
        {stats.passed === null ? <Placeholder /> : null}
      </div>

      <div
        style={{
          marginTop: 28,
          display: 'flex',
          alignItems: 'center',
          fontFamily: mono,
          fontSize: 34,
          color: colors.muted,
          opacity: median,
        }}
      >
        median build: {stats.medianMinutes === null ? '—' : `${stats.medianMinutes} min`}
        {stats.medianMinutes === null ? <Placeholder /> : null}
      </div>

      <div
        style={{
          marginTop: 96,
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
