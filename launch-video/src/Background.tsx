import {AbsoluteFill, useCurrentFrame} from 'remotion';

// Shared backdrop for every scene: black base, vertical gradient,
// faint 64px grid (white 3.5%), and a slow-breathing blue radial glow.
export const Background = () => {
  const frame = useCurrentFrame();
  const glow = 0.14 + 0.03 * Math.sin(frame / 45);
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, #0B0D13 0%, #050608 100%)'}} />
      <AbsoluteFill
        style={{
          backgroundImage:
            'linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)',
          backgroundSize: '64px 64px',
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 55% 45% at 50% 45%, rgba(110,134,255,${glow}) 0%, rgba(110,134,255,0) 70%)`,
        }}
      />
    </AbsoluteFill>
  );
};
