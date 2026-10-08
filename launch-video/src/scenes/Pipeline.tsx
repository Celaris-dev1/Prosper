import {AbsoluteFill, Audio, Sequence, interpolate, useCurrentFrame} from 'remotion';
import {mono, sans} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {useAudioAssets} from '../audio';

type Row = {
  text: string;
  kind?: 'fail-then-pass';
  passText?: string;
};

const ROWS: Row[] = [
  {text: 'Decompose into 9 units'},
  {text: 'Write units (parallel)'},
  {text: 'Check: syntax, types, contracts'},
  {text: 'Play in headless browser'},
  {text: 'Play test failed: car falls through track', kind: 'fail-then-pass', passText: 'Repair round 1 — fixed'},
  {text: 'Brief check: title, text, art'},
  {text: 'Licence audit: all assets cleared'},
];

const STEP = 44; // 3 beats at 123 BPM
const FIRST = 0;
const TICK_DELAY = 15; // one beat after the row appears
const FAIL_TO_PASS = 30; // frames after the fail row appears

const rowStart = (i: number) => FIRST + i * STEP;

const Tick = ({frame, start, color, glyph}: {frame: number; start: number; color: string; glyph: string}) => {
  const on = frame >= start + TICK_DELAY;
  return (
    <span
      style={{
        display: 'inline-flex',
        width: 48,
        justifyContent: 'center',
        color: on ? color : colors.muted,
        fontFamily: mono,
        fontSize: 38,
        opacity: on ? 1 : 0.7,
      }}
    >
      {on ? glyph : '·'}
    </span>
  );
};

export const Pipeline = () => {
  const frame = useCurrentFrame();
  const audio = useAudioAssets();
  const panelIn = ramp(frame, 0, 22);
  const out = lin(frame, 282, 18, 1, 0);

  const done = ROWS.reduce((n, _, i) => n + (frame >= rowStart(i) + TICK_DELAY ? 1 : 0), 0);
  const progress = done / ROWS.length;

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: panelIn * out}}>
      <div
        style={{
          width: 1200,
          boxSizing: 'border-box',
          padding: '48px 64px 56px',
          background: colors.panel,
          border: `1px solid ${colors.line}`,
          borderRadius: 16,
          boxShadow: '0 40px 100px rgba(0,0,0,0.6)',
          transform: `translateY(${(1 - panelIn) * 16}px)`,
        }}
      >
        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 28}}>
          <span style={{fontFamily: sans, fontWeight: 500, fontSize: 32, color: colors.text}}>Pipeline</span>
          <span style={{fontFamily: mono, fontSize: 28, color: colors.muted}}>
            gates {done}/{ROWS.length}
          </span>
        </div>

        {ROWS.map((row, i) => {
          const start = rowStart(i);
          const appear = ramp(frame, start, 10);
          const isFail = row.kind === 'fail-then-pass';
          const swap = isFail ? ramp(frame, start + FAIL_TO_PASS, 10) : 0;
          const failOn = isFail && frame >= start + TICK_DELAY;
          return (
            <div
              key={i}
              style={{
                display: 'flex',
                alignItems: 'center',
                height: 80,
                opacity: appear,
                transform: `translateX(${(1 - appear) * -14}px)`,
                fontFamily: mono,
                fontSize: 38,
                color: colors.text,
              }}
            >
              {isFail ? (
                <span
                  style={{
                    display: 'inline-flex',
                    width: 48,
                    justifyContent: 'center',
                    fontSize: 38,
                    fontFamily: mono,
                    color: swap > 0.5 ? colors.pass : frame >= start + TICK_DELAY ? colors.fail : colors.muted,
                  }}
                >
                  {frame >= start + TICK_DELAY ? (swap > 0.5 ? '✓' : '✕') : '·'}
                </span>
              ) : (
                <Tick frame={frame} start={start} color={colors.pass} glyph="✓" />
              )}
              <span style={{position: 'relative', display: 'inline-block'}}>
                {isFail ? (
                  <>
                    <span
                      style={{
                        color: colors.fail,
                        opacity: failOn ? 1 - swap : 0,
                        whiteSpace: 'pre',
                      }}
                    >
                      {row.text}
                    </span>
                    <span
                      style={{
                        position: 'absolute',
                        left: 0,
                        top: 0,
                        color: colors.pass,
                        opacity: swap,
                        whiteSpace: 'pre',
                      }}
                    >
                      {row.passText}
                    </span>
                  </>
                ) : (
                  <span style={{whiteSpace: 'pre'}}>{row.text}</span>
                )}
              </span>
            </div>
          );
        })}

        <div style={{marginTop: 36, height: 6, borderRadius: 3, background: colors.line, overflow: 'hidden'}}>
          <div
            style={{
              height: '100%',
              width: `${interpolate(progress, [0, 1], [0, 100], CLAMP)}%`,
              background: colors.accent,
              boxShadow: `0 0 14px ${colors.accent}`,
            }}
          />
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
