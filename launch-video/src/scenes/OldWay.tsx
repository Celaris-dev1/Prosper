import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {mono, sans, serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';

const WINDOWS = [
  {label: 'Engine', x: -150, y: -50, rot: -6},
  {label: '3D modeler', x: 90, y: -80, rot: 4},
  {label: 'Asset store', x: -50, y: 40, rot: -3},
  {label: 'Shader graph', x: 140, y: 60, rot: 7},
  {label: 'Rigging', x: -230, y: 70, rot: 5},
  {label: 'Physics', x: 230, y: -20, rot: -5},
  {label: 'Build settings', x: 0, y: -10, rot: -1},
];

const W = 560;
const H = 330;

const Window = ({label, index}: {label: string; index: number}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const w = WINDOWS[index];
  const p = spring({frame: frame - (6 + index * 14), fps, config: {damping: 200}});
  const drop = interpolate(p, [0, 1], [640, 0], CLAMP);
  const rot = interpolate(p, [0, 1], [0, w.rot], CLAMP);
  return (
    <div
      style={{
        position: 'absolute',
        left: 960 - W / 2 + w.x,
        top: 540 - H / 2 + w.y,
        width: W,
        height: H,
        transform: `translateY(${drop}px) rotate(${rot}deg)`,
        background: colors.raised,
        border: `1px solid ${colors.lineStrong}`,
        borderRadius: 14,
        boxShadow: '0 30px 80px rgba(0,0,0,0.6)',
        overflow: 'hidden',
        zIndex: index,
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 8,
          padding: '14px 18px',
          borderBottom: `1px solid ${colors.line}`,
        }}
      >
        {[0, 1, 2].map((d) => (
          <span key={d} style={{width: 10, height: 10, borderRadius: 5, background: colors.lineStrong}} />
        ))}
        <span
          style={{
            marginLeft: 14,
            fontFamily: sans,
            fontSize: 26,
            fontWeight: 500,
            color: colors.text2,
          }}
        >
          {label}
        </span>
      </div>
      <div style={{padding: 24, display: 'flex', flexDirection: 'column', gap: 16}}>
        {[0.9, 0.7, 0.8, 0.5].map((f, i) => (
          <div key={i} style={{height: 14, width: `${f * 100}%`, borderRadius: 7, background: colors.line}} />
        ))}
      </div>
    </div>
  );
};

export const OldWay = () => {
  const frame = useCurrentFrame();
  const pile = lin(frame, 96, 34, 0, 1);
  const caption = ramp(frame, 40, 26);
  // A week counter that keeps ticking while nothing plays.
  const week = 1 + Math.floor(lin(frame, 14, 84, 0, 7));
  return (
    <AbsoluteFill style={{filter: `blur(${pile * 14}px)`, opacity: 1 - pile}}>
      {WINDOWS.map((_, i) => (
        <Window key={i} label={WINDOWS[i].label} index={i} />
      ))}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 84,
          textAlign: 'center',
          fontFamily: mono,
          fontSize: 40,
          letterSpacing: '0.2em',
          color: colors.amber,
          opacity: ramp(frame, 10, 14) * (1 - pile),
        }}
      >
        WEEK {week}
      </div>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 740,
          textAlign: 'center',
          fontFamily: serif,
          fontStyle: 'italic',
          fontWeight: 400,
          fontSize: 88,
          lineHeight: 1.05,
          color: colors.text,
          opacity: caption * (1 - pile),
          transform: `translateY(${(1 - caption) * 14}px)`,
        }}
      >
        Weeks of tools before anything plays.
      </div>
    </AbsoluteFill>
  );
};
