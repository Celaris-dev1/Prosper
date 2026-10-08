import {AbsoluteFill, Audio, Sequence, useCurrentFrame} from 'remotion';
import {mono, sans} from '../fonts';
import {colors} from '../theme';
import {lin, ramp} from '../motion';
import {useAudioAssets} from '../audio';

const CTA_CLICK_FRAME = 40; // CTA button starts to appear

export const End = () => {
  const frame = useCurrentFrame();
  const audio = useAudioAssets();
  const word = ramp(frame, 0, 30);
  const btn = ramp(frame, 40, 24);
  const url = ramp(frame, 66, 24);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: lin(frame, 0, 12)}}>
      <div
        style={{
          fontFamily: sans,
          fontWeight: 500,
          fontSize: 130,
          letterSpacing: '0.3em',
          marginRight: '-0.3em',
          color: colors.text,
          textTransform: 'uppercase',
          opacity: word,
          textShadow: '0 0 40px rgba(110,134,255,0.45)',
        }}
      >
        Prosper
      </div>
      <div
        style={{
          marginTop: 64,
          padding: '26px 56px',
          borderRadius: 14,
          background: colors.accent,
          color: '#fff',
          fontFamily: sans,
          fontWeight: 600,
          fontSize: 38,
          opacity: btn,
          transform: `translateY(${(1 - btn) * 14}px)`,
          boxShadow: '0 0 40px rgba(110,134,255,0.35)',
        }}
      >
        Get launch access
      </div>
      <div style={{marginTop: 40, fontFamily: mono, fontSize: 30, color: colors.muted, opacity: url}}>
        prolu.indevs.in
      </div>
      <Sequence from={CTA_CLICK_FRAME} durationInFrames={30}>
        {audio.click ? <Audio src={audio.click} volume={0.6} /> : null}
      </Sequence>
    </AbsoluteFill>
  );
};
