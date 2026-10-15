import {AbsoluteFill, Img, OffthreadVideo, Sequence, getStaticFiles, staticFile, useCurrentFrame} from 'remotion';
import {mono, sans} from '../fonts';
import {colors} from '../theme';
import {lin} from '../motion';
import {footageFile, footageSlotLens, footageSlotStarts, footageStills, footageTag, footageTitles} from '../footage';

// Real clip if public/footage/clipN.mp4 exists, otherwise a labelled placeholder.
const hasFile = (name: string) => getStaticFiles().some((f) => f.name === name);

const Slot = ({index}: {index: number}) => {
  const frame = useCurrentFrame();
  const n = index + 1;
  const footageSlotFrames = footageSlotLens[index];
  const file = footageFile(n);
  const title = footageTitles[index] ?? `Game ${n}`;
  const tag = footageTag(index);
  const has = hasFile(file);
  const still = footageStills[index];
  const hasStill = !has && !!still && hasFile(still);
  const inT = lin(frame, 0, 5);
  // slow push in, alternating direction per slot
  const push = 1 + (frame / footageSlotFrames) * 0.04;
  const drift = (index % 2 === 0 ? -1 : 1) * (frame / footageSlotFrames) * 12;

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
      <div
        style={{
          width: 1640,
          height: 966,
          borderRadius: 20,
          overflow: 'hidden',
          background: colors.panel,
          border: `1px solid ${colors.lineStrong}`,
          boxShadow: '0 60px 140px rgba(0,0,0,0.7)',
          opacity: inT,
          transform: `scale(${0.985 + inT * 0.015})`,
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        <div style={{height: 56, flexShrink: 0, display: 'flex', alignItems: 'center', gap: 10, padding: '0 22px', borderBottom: `1px solid ${colors.line}`, background: colors.bg}}>
          {[colors.fail, colors.amber, colors.pass].map((c, i) => (
            <span key={i} style={{width: 13, height: 13, borderRadius: 7, background: c, opacity: 0.8}} />
          ))}
          <span style={{marginLeft: 20, fontFamily: sans, fontSize: 22, color: colors.text}}>{title}</span>
          <span style={{marginLeft: 12, padding: '3px 10px', borderRadius: 6, border: `1px solid ${colors.lineStrong}`, fontFamily: mono, fontSize: 16, color: colors.text2}}>{tag}</span>
          <span style={{marginLeft: 'auto', padding: '6px 14px', borderRadius: 999, border: `1px solid ${colors.pass}`, fontFamily: mono, fontSize: 17, color: colors.pass}}>
            ✓ play test passed
          </span>
        </div>
        <div style={{position: 'relative', flex: 1, overflow: 'hidden'}}>
          {has ? (
            <OffthreadVideo
              src={staticFile(file)}
              startFrom={0}
              muted
              style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${push}) translateX(${drift}px)`}}
            />
          ) : hasStill ? (
            <Img
              src={staticFile(still)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                filter: 'contrast(1.05) saturate(1.1)',
                transform: `scale(${1.02 + (frame / footageSlotFrames) * 0.07}) translateX(${drift}px)`,
              }}
            />
          ) : (
            <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', fontFamily: mono, fontSize: 36, color: colors.muted}}>
              FOOTAGE {n}
            </AbsoluteFill>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const Footage = () => (
  <AbsoluteFill>
    {footageTitles.map((_, i) => (
      <Sequence key={i} from={footageSlotStarts[i]} durationInFrames={footageSlotLens[i]}>
        <Slot index={i} />
      </Sequence>
    ))}
  </AbsoluteFill>
);
