import {AbsoluteFill, Audio, interpolate, Sequence, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {mono, sans, serif} from '../fonts';
import {colors} from '../theme';
import {CLAMP, lin, ramp} from '../motion';
import {useAudioAssets} from '../audio';
import {Mark} from '../Logo';

const CTA_CLICK_FRAME = 62; // cursor presses the button

export const End = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const audio = useAudioAssets();
  const word = spring({frame: frame - 10, fps, config: {damping: 200}});
  const btn = ramp(frame, 34, 20);
  const press = interpolate(frame, [CTA_CLICK_FRAME - 2, CTA_CLICK_FRAME + 2, CTA_CLICK_FRAME + 10], [1, 0.95, 1], CLAMP);
  const ring = interpolate(frame, [CTA_CLICK_FRAME, CTA_CLICK_FRAME + 24], [0, 1], CLAMP);
  const url = ramp(frame, 74, 20);
  const sweep = interpolate(frame, [20, 56], [-30, 130], CLAMP);
  // cursor glides in to the button and clicks
  const cur = spring({frame: frame - 40, fps, config: {damping: 200}});

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: lin(frame, 0, 12)}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 40}}>
        <Mark cell={22} />
        <div
          style={{
            fontFamily: serif,
            fontStyle: 'italic',
            fontSize: 150,
            lineHeight: 1,
            color: colors.text,
            opacity: word,
            transform: `translateX(${(1 - word) * -30}px)`,
            WebkitMaskImage: `linear-gradient(100deg, #000 ${sweep - 30}%, rgba(0,0,0,0.55) ${sweep}%, #000 ${sweep + 30}%)`,
          }}
        >
          Prosper
        </div>
      </div>
      <div style={{position: 'relative', marginTop: 72}}>
        <div
          style={{
            position: 'absolute',
            inset: 0,
            borderRadius: 14,
            border: `2px solid ${colors.accentHi}`,
            opacity: (1 - ring) * (ring > 0 ? 1 : 0),
            transform: `scale(${1 + ring * 0.35})`,
          }}
        />
        <div
          style={{
            padding: '26px 56px',
            borderRadius: 14,
            background: colors.accent,
            color: '#fff',
            fontFamily: sans,
            fontWeight: 600,
            fontSize: 38,
            opacity: btn,
            transform: `translateY(${(1 - btn) * 14}px) scale(${press})`,
            boxShadow: `0 0 ${40 + ring * 30}px rgba(110,134,255,${0.35 + (1 - ring) * ring * 0.8})`,
          }}
        >
          Get launch access
        </div>
        <svg
          width="44"
          height="44"
          viewBox="0 0 24 24"
          style={{
            position: 'absolute',
            left: interpolate(cur, [0, 1], [520, 250]),
            top: interpolate(cur, [0, 1], [260, 60]),
            opacity: cur * lin(frame, 120, 20, 1, 0),
          }}
        >
          <path d="M4 2l16 10-7 1.5L9.5 21z" fill={colors.text} stroke={colors.bg} strokeWidth="1.2" />
        </svg>
      </div>
      <div style={{marginTop: 44, fontFamily: mono, fontSize: 30, color: colors.muted, opacity: url}}>
        prolu.indevs.in
      </div>
      <Sequence from={CTA_CLICK_FRAME} durationInFrames={30}>
        {audio.click ? <Audio src={audio.click} volume={0.6} /> : null}
      </Sequence>
    </AbsoluteFill>
  );
};
