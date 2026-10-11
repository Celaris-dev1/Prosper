import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {mono, serif} from '../fonts';
import {colors} from '../theme';
import {lin} from '../motion';
import {Mark, markSize} from '../Logo';

const TAGLINE = 'The AI game builder that plays every build.';

export const Wordmark = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const out = lin(frame, 76, 14, 1, 0);
  const textIn = spring({frame: frame - 26, fps, config: {damping: 200}});
  const chars = Math.max(0, Math.floor((frame - 44) * 1.6));
  const sweep = interpolate(frame, [30, 60], [-30, 130], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: out}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 44 * textIn}}>
        <Mark cell={28} />
        <div style={{overflow: 'hidden', maxWidth: 900 * textIn}}>
          <div
            style={{
              fontFamily: serif,
              fontStyle: 'italic',
              fontSize: 190,
              lineHeight: 1,
              color: colors.text,
              whiteSpace: 'nowrap',
              transform: `translateX(${(1 - textIn) * -60}px)`,
              WebkitMaskImage: `linear-gradient(100deg, #000 ${sweep - 30}%, rgba(0,0,0,0.55) ${sweep}%, #000 ${sweep + 30}%)`,
            }}
          >
            Prosper
          </div>
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          top: 540 + markSize(28) / 2 + 70,
          fontFamily: mono,
          fontSize: 34,
          letterSpacing: '0.04em',
          color: colors.text2,
          whiteSpace: 'pre',
        }}
      >
        {TAGLINE.slice(0, chars)}
        <span style={{opacity: chars > 0 && chars < TAGLINE.length + 8 && Math.floor(frame / 8) % 2 === 0 ? 1 : 0, color: colors.accent}}>▍</span>
      </div>
    </AbsoluteFill>
  );
};
