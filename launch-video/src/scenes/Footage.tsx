import {AbsoluteFill, OffthreadVideo, Sequence, getStaticFiles, staticFile, useCurrentFrame} from 'remotion';
import {mono, sans} from '../fonts';
import {colors} from '../theme';
import {lin} from '../motion';
import {footageFile, footageSlotFrames, footageTag, footageTitles} from '../footage';

// Real clip if public/footage/clipN.mp4 exists, otherwise a labelled placeholder.
const hasFile = (name: string) => getStaticFiles().some((f) => f.name === name);

const Slot = ({index}: {index: number}) => {
  const frame = useCurrentFrame();
  const n = index + 1;
  const file = footageFile(n);
  const title = footageTitles[index] ?? `Game ${n}`;
  const tag = footageTag(index);
  const fade = lin(frame, 0, 6);
  const has = hasFile(file);

  return (
    <AbsoluteFill style={{opacity: fade, background: colors.panel}}>
      {has ? (
        <AbsoluteFill>
          <OffthreadVideo src={staticFile(file)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
          <div style={{fontFamily: mono, fontSize: 36, color: colors.muted, letterSpacing: '0.12em'}}>
            FOOTAGE {n}
          </div>
          <div style={{marginTop: 24, fontFamily: sans, fontWeight: 600, fontSize: 96, color: colors.text}}>
            {title}
          </div>
          <div style={{marginTop: 40, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8, fontFamily: mono, fontSize: 32}}>
            {footageTitles.map((t, i) => (
              <span key={t} style={{fontSize: 32, color: i === index ? colors.accentHi : colors.muted}}>
                {i === index ? '▸ ' : '  '}
                {t}
              </span>
            ))}
          </div>
        </AbsoluteFill>
      )}
      <div
        style={{
          position: 'absolute',
          top: 36,
          right: 44,
          padding: '8px 16px',
          borderRadius: 8,
          border: `1px solid ${colors.lineStrong}`,
          background: 'rgba(7,8,11,0.8)',
          fontFamily: mono,
          fontSize: 24,
          color: colors.text2,
        }}
      >
        {tag}
      </div>
    </AbsoluteFill>
  );
};

export const Footage = () => (
  <AbsoluteFill>
    {footageTitles.map((_, i) => (
      <Sequence key={i} from={i * footageSlotFrames} durationInFrames={footageSlotFrames}>
        <Slot index={i} />
      </Sequence>
    ))}
  </AbsoluteFill>
);
