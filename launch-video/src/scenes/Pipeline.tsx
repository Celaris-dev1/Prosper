import {AbsoluteFill, Audio, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {mono, sans} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {useAudioAssets} from '../audio';

// Same window as the Prompt scene, so the cut reads as one app.
const WIN = {left: 240, top: 150, width: 1440, height: 780};

type Row = {text: string; failText?: string};
const ROWS: Row[] = [
  {text: 'Decompose into 9 units'},
  {text: 'Write units in parallel'},
  {text: 'Check syntax, types, contracts'},
  {text: 'Play in headless browser'},
  {text: 'Repair round 1: fixed', failText: 'Play test: car falls through track'},
  {text: 'Brief check: title, text, art'},
  {text: 'Licence audit: all assets cleared'},
];
const FAIL_ROW = 4;

const BEAT = 17.4; // 103.4 BPM at 30 fps
const STEP = 35; // 2 beats per gate
const TICK_DELAY = 17; // one beat after the row appears
const FAIL_TO_PASS = 35; // two beats of red before the repair lands
const rowStart = (i: number) => i * STEP;

const UNITS: {name: string; model: string}[] = [
  {name: 'track', model: 'sonnet'},
  {name: 'car physics', model: 'gemini'},
  {name: 'camera', model: 'codestral'},
  {name: 'ghost lap', model: 'sonnet'},
  {name: 'item boxes', model: 'gemini'},
  {name: 'HUD', model: 'codestral'},
  {name: 'audio', model: 'gemini'},
  {name: 'menu', model: 'codestral'},
  {name: 'integration', model: 'sonnet'},
];

// Rounded-rectangle race track for the headless play preview.
const TRACK = {x: 40, y: 40, w: 520, h: 200, r: 90};
const trackPoint = (t: number) => {
  // walk the perimeter of a stadium shape, t in [0,1)
  const {x, y, w, h, r} = TRACK;
  const straight = w - 2 * r;
  const arc = Math.PI * (h / 2);
  const total = 2 * straight + 2 * arc;
  let d = ((t % 1) + 1) % 1 * total;
  const cy = y + h / 2;
  if (d < straight) return {x: x + r + d, y: y};
  d -= straight;
  if (d < arc) {
    const a = -Math.PI / 2 + (d / arc) * Math.PI;
    return {x: x + w - r + Math.cos(a) * (h / 2), y: cy + Math.sin(a) * (h / 2)};
  }
  d -= arc;
  if (d < straight) return {x: x + w - r - d, y: y + h};
  d -= straight;
  const a = Math.PI / 2 + (d / arc) * Math.PI;
  return {x: x + r + Math.cos(a) * (h / 2), y: cy + Math.sin(a) * (h / 2)};
};

export const Pipeline = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const audio = useAudioAssets();
  const out = lin(frame, 266, 18, 1, 0);

  const failAt = rowStart(FAIL_ROW) + TICK_DELAY;
  const fixedAt = rowStart(FAIL_ROW) + FAIL_TO_PASS;
  const failing = frame >= failAt && frame < fixedAt;
  const done = ROWS.reduce((n, _, i) => n + (frame >= rowStart(i) + TICK_DELAY && !(i === FAIL_ROW && frame < fixedAt) ? 1 : 0), 0);
  const playOn = frame >= rowStart(3);
  // red flash on failure, green flash on repair
  const failFlash = failing ? 1 - lin(frame, failAt, 14, 0, 1) : 0;
  const fixFlash = frame >= fixedAt ? 1 - lin(frame, fixedAt, 20, 0, 1) : 0;
  const pulse = 0.5 + 0.5 * Math.sin((frame / BEAT) * Math.PI * 2);

  // Car: drives, falls off at the failure, then laps cleanly after repair.
  const lap = (f: number) => (f - rowStart(3)) / 70;
  const carT = failing ? lap(failAt) : lap(frame);
  const carP = trackPoint(carT);
  const fallY = failing ? lin(frame, failAt, 10, 0, 60) : 0;
  const carOpacity = failing ? 1 - lin(frame, failAt + 4, 8, 0, 1) : 1;

  return (
    <AbsoluteFill style={{opacity: out}}>
      <div
        style={{
          position: 'absolute',
          left: WIN.left,
          top: WIN.top,
          width: WIN.width,
          height: WIN.height,
          borderRadius: 20,
          background: colors.panel,
          border: `1px solid ${colors.lineStrong}`,
          boxShadow: `0 60px 140px rgba(0,0,0,0.7), 0 0 ${80 * failFlash}px rgba(255,107,122,${0.5 * failFlash}), 0 0 ${80 * fixFlash}px rgba(91,211,138,${0.45 * fixFlash})`,
          overflow: 'hidden',
        }}
      >
        {/* title bar with live status */}
        <div style={{height: 56, display: 'flex', alignItems: 'center', gap: 10, padding: '0 22px', borderBottom: `1px solid ${colors.line}`, background: colors.bg}}>
          {[colors.fail, colors.amber, colors.pass].map((c, i) => (
            <span key={i} style={{width: 13, height: 13, borderRadius: 7, background: c, opacity: 0.8}} />
          ))}
          <span style={{marginLeft: 20, fontFamily: mono, fontSize: 18, color: colors.muted}}>prosper · building “Neon Racer 3D”</span>
          <span
            style={{
              marginLeft: 'auto',
              padding: '6px 14px',
              borderRadius: 999,
              fontFamily: mono,
              fontSize: 17,
              color: failing ? colors.fail : frame >= rowStart(6) + TICK_DELAY ? colors.pass : colors.accentHi,
              border: `1px solid ${failing ? colors.fail : frame >= rowStart(6) + TICK_DELAY ? colors.pass : colors.accent}`,
              background: 'rgba(255,255,255,0.03)',
            }}
          >
            {failing ? '● repairing' : frame >= rowStart(6) + TICK_DELAY ? '● passed' : `● building ${'.'.repeat(1 + (Math.floor(frame / 8) % 3))}`}
          </span>
        </div>

        {/* units grid */}
        <div style={{position: 'absolute', left: 48, top: 92, fontFamily: mono, fontSize: 16, letterSpacing: '0.14em', color: colors.muted}}>UNITS</div>
        <div style={{position: 'absolute', left: 48, top: 124, width: 640, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12}}>
          {UNITS.map((u, i) => {
            const appear = spring({frame: frame - 4 - i * 2, fps, config: {damping: 16, mass: 0.5}});
            const fill = interpolate(frame, [STEP + i * 5, STEP + i * 5 + 26], [0, 1], CLAMP);
            const isInt = u.name === 'integration';
            const red = isInt && failing;
            const accent = red ? colors.fail : fill >= 1 ? colors.pass : colors.accent;
            return (
              <div
                key={u.name}
                style={{
                  position: 'relative',
                  height: 84,
                  borderRadius: 12,
                  background: colors.raised,
                  border: `1px solid ${red ? colors.fail : fill >= 1 ? 'rgba(91,211,138,0.45)' : colors.lineStrong}`,
                  overflow: 'hidden',
                  opacity: appear,
                  transform: `scale(${0.9 + appear * 0.1})`,
                  padding: '14px 16px',
                  boxSizing: 'border-box',
                }}
              >
                <div style={{position: 'absolute', left: 0, bottom: 0, height: 4, width: `${fill * 100}%`, background: accent, boxShadow: `0 0 10px ${accent}`}} />
                <div style={{fontFamily: sans, fontSize: 22, color: colors.text}}>{u.name}</div>
                <div style={{marginTop: 6, display: 'flex', justifyContent: 'space-between', fontFamily: mono, fontSize: 16, color: colors.muted}}>
                  <span>{u.model}</span>
                  <span style={{color: accent}}>{red ? '✕' : fill >= 1 ? '✓' : `${Math.round(fill * 100)}%`}</span>
                </div>
              </div>
            );
          })}
        </div>

        {/* headless play preview */}
        <div style={{position: 'absolute', left: 48, top: 436, fontFamily: mono, fontSize: 16, letterSpacing: '0.14em', color: colors.muted}}>
          HEADLESS PLAY TEST {playOn ? <span style={{color: failing ? colors.fail : colors.pass}}>● live</span> : null}
        </div>
        <div
          style={{
            position: 'absolute',
            left: 48,
            top: 468,
            width: 640,
            height: 280,
            borderRadius: 12,
            background: '#05060A',
            border: `1px solid ${failing ? colors.fail : colors.lineStrong}`,
            overflow: 'hidden',
            opacity: ramp(frame, rowStart(3) - 10, 12),
          }}
        >
          <svg width={640} height={280} viewBox="0 0 640 280">
            <defs>
              <filter id="neon" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="4" result="b" />
                <feMerge>
                  <feMergeNode in="b" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>
            <rect x={TRACK.x} y={TRACK.y} width={TRACK.w} height={TRACK.h} rx={TRACK.r} fill="none" stroke={colors.lineStrong} strokeWidth={34} />
            <rect x={TRACK.x} y={TRACK.y} width={TRACK.w} height={TRACK.h} rx={TRACK.r} fill="none" stroke={colors.accent} strokeOpacity={0.6} strokeWidth={2} strokeDasharray="14 12" filter="url(#neon)" />
            {/* gap in the track where the car falls through */}
            {failing ? <rect x={trackPoint(lap(failAt)).x - 18} y={TRACK.y - 20} width={36} height={40} fill={colors.fail} opacity={0.35 + 0.3 * pulse} /> : null}
            {/* ghost lap trail after the fix */}
            {frame >= fixedAt
              ? [6, 12, 18].map((k) => {
                  const p = trackPoint(lap(frame - k));
                  return <circle key={k} cx={p.x} cy={p.y} r={8} fill={colors.accentHi} opacity={0.25 - k * 0.01} />;
                })
              : null}
            <g transform={`translate(${carP.x}, ${carP.y + fallY})`} opacity={carOpacity}>
              <rect x={-14} y={-8} width={28} height={16} rx={4} fill={failing ? colors.fail : colors.pass} filter="url(#neon)" />
            </g>
            <text x={600} y={262} textAnchor="end" fontFamily="Geist Mono, monospace" fontSize={16} fill={failing ? colors.fail : colors.muted}>
              {failing ? 'fell through track at lap 0.4' : frame >= fixedAt ? `lap ${Math.max(1, Math.floor(lap(frame)))} · ghost on` : 'driving…'}
            </text>
          </svg>
        </div>

        {/* gates */}
        <div style={{position: 'absolute', left: 740, top: 92, fontFamily: mono, fontSize: 16, letterSpacing: '0.14em', color: colors.muted}}>
          GATES <span style={{color: colors.text2}}>{done}/{ROWS.length}</span>
        </div>
        <div style={{position: 'absolute', left: 740, top: 124, width: 652}}>
          {ROWS.map((row, i) => {
            const start = rowStart(i);
            const appear = ramp(frame, start, 8);
            const on = frame >= start + TICK_DELAY;
            const isFail = i === FAIL_ROW;
            const showFail = isFail && on && frame < fixedAt;
            const fixed = isFail && frame >= fixedAt;
            const color = showFail ? colors.fail : on ? colors.pass : colors.muted;
            const text = showFail ? row.failText : isFail && !fixed ? row.failText : row.text;
            return (
              <div
                key={i}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 16,
                  height: 74,
                  padding: '0 18px',
                  marginBottom: 8,
                  borderRadius: 12,
                  background: showFail ? 'rgba(255,107,122,0.08)' : fixed ? `rgba(91,211,138,${0.06 + 0.1 * fixFlash})` : on ? 'rgba(255,255,255,0.02)' : 'transparent',
                  border: `1px solid ${showFail ? 'rgba(255,107,122,0.5)' : fixed ? 'rgba(91,211,138,0.4)' : on ? colors.line : 'transparent'}`,
                  opacity: appear,
                  transform: `translateX(${(1 - appear) * 20}px)`,
                }}
              >
                <span
                  style={{
                    width: 34,
                    height: 34,
                    borderRadius: 17,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    border: `2px solid ${color}`,
                    color,
                    fontFamily: mono,
                    fontSize: 18,
                    boxShadow: on ? `0 0 12px ${color}` : 'none',
                    flexShrink: 0,
                  }}
                >
                  {showFail ? '✕' : on ? '✓' : ''}
                </span>
                <span style={{fontFamily: mono, fontSize: 25, color: showFail ? colors.fail : on ? colors.text : colors.text2, whiteSpace: 'nowrap'}}>{text}</span>
              </div>
            );
          })}
        </div>
      </div>

      {ROWS.map((_, i) => (
        <Sequence key={i} from={rowStart(i) + TICK_DELAY} durationInFrames={12}>
          {audio.tick ? <Audio src={audio.tick} volume={0.35} /> : null}
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
