import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {sans} from './fonts';
import {colors} from './theme';
import {lin} from './motion';
import {SCENES} from './Video';

// Burned-in captions for muted autoplay. Frames are absolute (30 fps).

const getCaptions = (): {from: number; to: number; text: string}[] => { const S = SCENES; return [
  {from: S.wordmark.from + 14, to: S.wordmark.from + S.wordmark.dur, text: 'Prosper: the AI game builder that plays every build.'},
  {from: S.prompt.from + 10, to: S.prompt.from + S.prompt.dur, text: 'Describe it. Prosper plans, writes, plays and repairs it.'},
  {from: S.pipeline.from + 10, to: S.pipeline.from + S.pipeline.dur, text: 'Units are written in parallel, checked, then played in a headless browser.'},
  {from: S.footage.from + 10, to: S.footage.from + S.footage.dur, text: 'Real games, play-tested before you ever see them.'},
  {from: S.numbers.from + 20, to: S.numbers.from + S.numbers.dur, text: '85% of 2D builds and 55% of 3D builds play. 3D is work in progress.'},
  {from: S.end.from + 8, to: S.end.from + S.end.dur, text: 'Get launch access.'},
]; };

export const Captions = () => {
  const frame = useCurrentFrame();
  const c = getCaptions().find((x) => frame >= x.from && frame < x.to);
  if (!c) return null;
  const o = Math.min(lin(frame, c.from, 6, 0, 1), lin(frame, c.to - 6, 6, 1, 0));
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 26, pointerEvents: 'none'}}>
      <div
        style={{
          maxWidth: 1500,
          padding: '12px 28px',
          borderRadius: 12,
          background: 'rgba(0,0,0,0.72)',
          border: `1px solid ${colors.lineStrong}`,
          fontFamily: sans,
          fontSize: 38,
          lineHeight: 1.25,
          textAlign: 'center',
          color: colors.text,
          opacity: o,
        }}
      >
        {c.text}
      </div>
    </AbsoluteFill>
  );
};
