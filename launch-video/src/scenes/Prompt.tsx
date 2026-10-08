import {AbsoluteFill, Audio, Sequence, interpolate, useCurrentFrame} from 'remotion';
import {sans} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {useAudioAssets} from '../audio';

const PROMPT = 'A neon 3D racer with ghost laps and item boxes';
const PANEL = {left: 410, top: 300, width: 1100, height: 420};
// Send button, in absolute frame coordinates.
const BTN = {left: 1290, top: 616, width: 180, height: 64};
const BTN_CENTER = {x: BTN.left + BTN.width / 2, y: BTN.top + BTN.height / 2};
const CLICK_FRAME = 195; // 18.5 s into the video (360 + 195 = 555)

export const Prompt = () => {
  const frame = useCurrentFrame();
  const audio = useAudioAssets();

  const panelIn = ramp(frame, 0, 24);
  const panelOut = lin(frame, 214, 22, 1, 0);
  const typed = Math.floor(interpolate(frame, [30, 100], [0, PROMPT.length], CLAMP));
  const blink = Math.floor(frame / 15) % 2 === 0;

  // Cursor glides from bottom-right to the send button, then clicks.
  const cur = {
    x: interpolate(frame, [150, 192], [1620, BTN_CENTER.x], CLAMP),
    y: interpolate(frame, [150, 192], [880, BTN_CENTER.y], CLAMP),
  };
  const cursorOpacity = lin(frame, 146, 10, 0, 1) * (1 - lin(frame, 206, 12, 0, 1));
  const pressed = frame >= CLICK_FRAME && frame < CLICK_FRAME + 8;
  const ripple = lin(frame, CLICK_FRAME, 18, 0, 1);
  const btnScale = pressed ? 0.96 : 1;

  return (
    <AbsoluteFill style={{opacity: panelOut}}>
      <div
        style={{
          position: 'absolute',
          left: PANEL.left,
          top: PANEL.top,
          width: PANEL.width,
          height: PANEL.height,
          boxSizing: 'border-box',
          padding: 40,
          background: colors.panel,
          border: `1px solid ${colors.line}`,
          borderRadius: 16,
          boxShadow: '0 40px 100px rgba(0,0,0,0.6)',
          opacity: panelIn,
          transform: `translateY(${(1 - panelIn) * 20}px)`,
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 14, fontFamily: sans, fontWeight: 500, fontSize: 30, color: colors.text}}>
          <span style={{width: 10, height: 10, borderRadius: 5, background: colors.accent, boxShadow: `0 0 12px ${colors.accent}`}} />
          Conductor
        </div>
        <div
          style={{
            marginTop: 28,
            height: 150,
            boxSizing: 'border-box',
            padding: 24,
            background: colors.raised,
            border: `1px solid ${colors.lineStrong}`,
            borderRadius: 12,
            fontFamily: sans,
            fontSize: 38,
            lineHeight: 1.35,
            color: colors.text,
          }}
        >
          {PROMPT.slice(0, typed)}
          <span
            style={{
              display: 'inline-block',
              width: 3,
              height: 40,
              marginLeft: 4,
              verticalAlign: 'middle',
              background: colors.accentHi,
              opacity: blink ? 1 : 0,
            }}
          />
        </div>
        <div
          style={{
            position: 'absolute',
            left: BTN.left - PANEL.left,
            top: BTN.top - PANEL.top,
            width: BTN.width,
            height: BTN.height,
            boxSizing: 'border-box',
            borderRadius: 12,
            background: colors.accent,
            color: '#fff',
            fontFamily: sans,
            fontWeight: 600,
            fontSize: 26,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transform: `scale(${btnScale})`,
            boxShadow: `0 0 ${20 + ripple * 30}px rgba(110,134,255,${0.5 - ripple * 0.4})`,
          }}
        >
          Send
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          width: 1920,
          height: 1080,
          pointerEvents: 'none',
        }}
      >
        <svg
          width={36}
          height={36}
          viewBox="0 0 24 24"
          style={{
            position: 'absolute',
            left: cur.x,
            top: cur.y,
            opacity: cursorOpacity,
            filter: 'drop-shadow(0 4px 8px rgba(0,0,0,0.6))',
          }}
        >
          <path d="M3 2 L3 19 L8 14.5 L11 21 L14 19.7 L11 13.3 L18 13.3 Z" fill="#fff" stroke="#000" strokeWidth="1" />
        </svg>
        <div
          style={{
            position: 'absolute',
            left: BTN_CENTER.x - 40 - ripple * 30,
            top: BTN_CENTER.y - 40 - ripple * 30,
            width: 80 + ripple * 60,
            height: 80 + ripple * 60,
            borderRadius: '50%',
            border: `2px solid ${colors.accentHi}`,
            opacity: (1 - ripple) * (frame >= CLICK_FRAME ? 1 : 0),
          }}
        />
      </div>
      <Sequence from={CLICK_FRAME} durationInFrames={30}>
        {audio.click ? <Audio src={audio.click} volume={0.6} /> : null}
      </Sequence>
    </AbsoluteFill>
  );
};
