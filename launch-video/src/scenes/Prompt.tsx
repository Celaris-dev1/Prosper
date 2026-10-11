import {AbsoluteFill, Audio, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {mono, sans, serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {useAudioAssets} from '../audio';
import {Mark} from '../Logo';

const PROMPT = 'A neon 3D racer with ghost laps and item boxes';
// Window and its parts, in absolute 1920x1080 coordinates.
const WIN = {left: 240, top: 150, width: 1440, height: 780};
const SIDEBAR = 300;
const MAIN = {left: WIN.left + SIDEBAR + 64, right: WIN.left + WIN.width - 64};
const BOX = {left: MAIN.left, top: 380, width: MAIN.right - MAIN.left, height: 230};
const BTN = {left: BOX.left + BOX.width - 24 - 190, top: BOX.top + BOX.height - 24 - 68, width: 190, height: 68};
const BTN_CENTER = {x: BTN.left + BTN.width / 2, y: BTN.top + BTN.height / 2};
const CLICK_FRAME = 198; // on a beat of the bed (video frame 562)

const PROJECTS = ['Mossy Ruins', 'Cozy City', 'Star Shooter'];
const CHIPS: {label: string; value: string; at: number; color: string}[] = [
  {label: 'genre', value: 'Racing', at: 104, color: colors.accentHi},
  {label: 'engine', value: 'three.js', at: 113, color: colors.accentHi},
  {label: 'add-ons', value: 'ghost lap · item boxes', at: 122, color: colors.pass},
  {label: 'assets', value: 'licensed only', at: 131, color: colors.amber},
];
const PLAN = ['track', 'car physics', 'camera', 'ghost lap', 'item boxes', 'HUD', 'audio', 'menu', 'integration'];

const Chip = ({label, value, color, t}: {label: string; value: string; color: string; t: number}) => (
  <div
    style={{
      display: 'flex',
      alignItems: 'center',
      gap: 10,
      padding: '10px 18px',
      borderRadius: 999,
      background: colors.raised,
      border: `1px solid ${colors.lineStrong}`,
      fontFamily: mono,
      fontSize: 22,
      opacity: t,
      transform: `translateY(${(1 - t) * 12}px) scale(${0.9 + t * 0.1})`,
    }}
  >
    <span style={{color: colors.muted}}>{label}</span>
    <span style={{color}}>{value}</span>
  </div>
);

export const Prompt = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const audio = useAudioAssets();

  const winIn = spring({frame, fps, config: {damping: 200}});
  const out = lin(frame, 222, 18, 1, 0);
  const typed = Math.floor(interpolate(frame, [26, 96], [0, PROMPT.length], CLAMP));
  const blink = Math.floor(frame / 15) % 2 === 0;
  // slow push toward the prompt box
  const push = interpolate(frame, [0, 240], [1, 1.05], CLAMP);

  const cur = {
    x: interpolate(frame, [150, 190], [1720, BTN_CENTER.x], {...CLAMP, easing: (t) => 1 - Math.pow(1 - t, 3)}),
    y: interpolate(frame, [150, 190], [1000, BTN_CENTER.y], {...CLAMP, easing: (t) => 1 - Math.pow(1 - t, 3)}),
  };
  const cursorOpacity = lin(frame, 146, 8, 0, 1) * (1 - lin(frame, 214, 10, 0, 1));
  const pressed = frame >= CLICK_FRAME && frame < CLICK_FRAME + 6;
  const ripple = lin(frame, CLICK_FRAME, 18, 0, 1);
  // a light beam travels round the prompt box border while typing
  const beam = (frame * 2.2) % 360;
  const focus = ramp(frame, 18, 12) * (1 - ramp(frame, CLICK_FRAME + 4, 10));

  return (
    <AbsoluteFill style={{opacity: out, transform: `scale(${push})`, transformOrigin: `${BTN_CENTER.x}px ${BTN_CENTER.y}px`}}>
      {/* window */}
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
          boxShadow: '0 60px 140px rgba(0,0,0,0.7), 0 0 0 1px rgba(110,134,255,0.06)',
          overflow: 'hidden',
          opacity: winIn,
          transform: `translateY(${(1 - winIn) * 40}px) scale(${0.97 + winIn * 0.03})`,
        }}
      >
        {/* title bar */}
        <div style={{height: 56, display: 'flex', alignItems: 'center', gap: 10, padding: '0 22px', borderBottom: `1px solid ${colors.line}`, background: colors.bg}}>
          {[colors.fail, colors.amber, colors.pass].map((c, i) => (
            <span key={i} style={{width: 13, height: 13, borderRadius: 7, background: c, opacity: 0.8}} />
          ))}
          <span style={{marginLeft: 20, fontFamily: mono, fontSize: 18, color: colors.muted}}>prosper · conductor</span>
          <span style={{marginLeft: 'auto', fontFamily: mono, fontSize: 18, color: colors.pass}}>● local · your keys</span>
        </div>
        {/* sidebar */}
        <div style={{position: 'absolute', left: 0, top: 56, bottom: 0, width: SIDEBAR, borderRight: `1px solid ${colors.line}`, padding: '28px 24px', boxSizing: 'border-box'}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 36}}>
            <Mark cell={6} glow={0.5} />
            <span style={{fontFamily: serif, fontStyle: 'italic', fontSize: 34, color: colors.text}}>Prosper</span>
          </div>
          <div style={{fontFamily: mono, fontSize: 16, letterSpacing: '0.14em', color: colors.muted, marginBottom: 14}}>PROJECTS</div>
          <div style={{padding: '12px 14px', borderRadius: 10, background: 'rgba(110,134,255,0.12)', border: `1px solid rgba(110,134,255,0.35)`, fontFamily: sans, fontSize: 22, color: colors.text, marginBottom: 6}}>
            + New game
          </div>
          {PROJECTS.map((p, i) => (
            <div key={p} style={{display: 'flex', justifyContent: 'space-between', gap: 12, padding: '12px 14px', fontFamily: sans, fontSize: 20, color: colors.text2, whiteSpace: 'nowrap'}}>
              {p}
              <span style={{color: colors.pass, fontFamily: mono, fontSize: 15, flexShrink: 0}}>{i === 1 ? '2D' : '3D'} ✓</span>
            </div>
          ))}
        </div>
      </div>

      {/* main column (absolute so the button maths stays simple) */}
      <div style={{position: 'absolute', left: MAIN.left, top: 250, opacity: ramp(frame, 8, 16), fontFamily: serif, fontStyle: 'italic', fontSize: 64, color: colors.text}}>
        What should we build?
      </div>
      <div style={{position: 'absolute', left: MAIN.left, top: 336, opacity: ramp(frame, 12, 16), fontFamily: sans, fontSize: 24, color: colors.muted}}>
        Describe it. Prosper plans, writes, plays and repairs it.
      </div>

      {/* prompt box with travelling light on the border */}
      <div
        style={{
          position: 'absolute',
          left: BOX.left - 2,
          top: BOX.top - 2,
          width: BOX.width + 4,
          height: BOX.height + 4,
          borderRadius: 18,
          background: `conic-gradient(from ${beam}deg, transparent 0deg, ${colors.accent} 40deg, transparent 90deg, transparent 360deg)`,
          opacity: focus * winIn,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: BOX.left,
          top: BOX.top,
          width: BOX.width,
          height: BOX.height,
          boxSizing: 'border-box',
          padding: 28,
          borderRadius: 16,
          background: colors.raised,
          border: `1px solid ${colors.lineStrong}`,
          fontFamily: sans,
          fontSize: 46,
          lineHeight: 1.3,
          color: colors.text,
          opacity: winIn,
          boxShadow: `0 0 ${60 * focus}px rgba(110,134,255,${0.18 * focus})`,
        }}
      >
        {PROMPT.slice(0, typed)}
        <span style={{display: 'inline-block', width: 3, height: 46, marginLeft: 4, verticalAlign: 'middle', background: colors.accentHi, opacity: blink && frame < CLICK_FRAME ? 1 : 0}} />
      </div>

      {/* send button */}
      <div
        style={{
          position: 'absolute',
          left: BTN.left,
          top: BTN.top,
          width: BTN.width,
          height: BTN.height,
          borderRadius: 14,
          background: `linear-gradient(180deg, ${colors.accentHi}, ${colors.accent})`,
          color: '#fff',
          fontFamily: sans,
          fontWeight: 600,
          fontSize: 28,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 10,
          opacity: winIn,
          transform: `scale(${pressed ? 0.94 : 1})`,
          boxShadow: `0 10px 30px rgba(110,134,255,0.35), 0 0 ${ripple * 60}px rgba(110,134,255,${0.6 * (1 - ripple)})`,
        }}
      >
        Build <span style={{fontSize: 30}}>→</span>
      </div>

      {/* parsed chips */}
      <div style={{position: 'absolute', left: MAIN.left, top: BOX.top + BOX.height + 34, display: 'flex', gap: 14, flexWrap: 'wrap', width: BOX.width}}>
        {CHIPS.map((c) => (
          <Chip key={c.label} {...c} t={spring({frame: frame - c.at, fps, config: {damping: 14, mass: 0.5}})} />
        ))}
      </div>

      {/* after the click: the plan drops in as unit tiles */}
      <div style={{position: 'absolute', left: MAIN.left, top: BOX.top + BOX.height + 166, display: 'flex', gap: 10, flexWrap: 'wrap', width: BOX.width}}>
        {PLAN.map((u, i) => {
          const t = spring({frame: frame - CLICK_FRAME - 4 - i * 2, fps, config: {damping: 16, mass: 0.5}});
          return (
            <div
              key={u}
              style={{
                padding: '8px 14px',
                borderRadius: 8,
                border: `1px dashed ${colors.lineStrong}`,
                fontFamily: mono,
                fontSize: 19,
                color: colors.text2,
                opacity: t,
                transform: `translateY(${(1 - t) * -16}px)`,
              }}
            >
              {u}
            </div>
          );
        })}
      </div>

      {/* cursor + ripple */}
      <svg width={40} height={40} viewBox="0 0 24 24" style={{position: 'absolute', left: cur.x, top: cur.y, opacity: cursorOpacity, filter: 'drop-shadow(0 4px 8px rgba(0,0,0,0.6))'}}>
        <path d="M3 2 L3 19 L8 14.5 L11 21 L14 19.7 L11 13.3 L18 13.3 Z" fill="#fff" stroke="#000" strokeWidth="1" />
      </svg>
      <div
        style={{
          position: 'absolute',
          left: BTN_CENTER.x - 40 - ripple * 40,
          top: BTN_CENTER.y - 40 - ripple * 40,
          width: 80 + ripple * 80,
          height: 80 + ripple * 80,
          borderRadius: '50%',
          border: `2px solid ${colors.accentHi}`,
          opacity: (1 - ripple) * (frame >= CLICK_FRAME ? 1 : 0),
        }}
      />
      <Sequence from={CLICK_FRAME} durationInFrames={30}>
        {audio.click ? <Audio src={audio.click} volume={0.6} /> : null}
      </Sequence>
    </AbsoluteFill>
  );
};
