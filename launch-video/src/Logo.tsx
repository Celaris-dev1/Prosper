import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {colors} from './theme';

// The Prosper mark: a cube of blocks, an orbit and a pointer. Every piece flies in from a scattered spot and settles.
const LAV = '#A19BFD';
type Piece = {d?: string; circle?: [number, number, number]; fill?: string; stroke?: string; sw?: number; cut?: boolean};
const PIECES: Piece[] = [
  {d: 'M635 344 781 428 635 513 490 428Z', fill: '#fff'},
  {d: 'M484 460 618 537V670L484 584Z', fill: '#fff'},
  {d: 'M647 537 781 463V584L647 667Z', fill: LAV},
  {d: 'M364 560 487 632V798L364 727Z', fill: '#fff'},
  {d: 'M779 625 897 553V718L779 790Z', fill: LAV},
  {d: 'M632 692 745 759V802L701 875 632 910 520 847V760Z', fill: LAV},
  {d: 'M388 420C310 490 270 570 300 650 312 678 328 697 345 708', stroke: LAV, sw: 11},
  {d: 'M466 378C500 360 540 350 585 347', stroke: LAV, sw: 11},
  {d: 'M824 452C930 495 985 560 986 630 987 670 965 710 935 740', stroke: LAV, sw: 11},
  {d: 'M866 790C840 805 810 818 780 824', stroke: LAV, sw: 11},
  {circle: [428, 398, 30], fill: LAV},
  {circle: [906, 771, 27], fill: LAV},
  {d: 'M678 772 837 871 775 896 743 947 706 806Z', fill: LAV, stroke: colors.bg, sw: 10, cut: true},
];

// Deterministic scatter so every render is identical.
const rand = (n: number) => {
  const s = Math.sin(n * 12.9898) * 43758.5453;
  return s - Math.floor(s);
};

export const markSize = (cell: number) => Math.round(cell * 9);

// Pieces fly in from scattered positions starting at `start` (frames). `cell` sets the size (the mark is 9 cells wide).
export const Mark = ({cell = 20, start = 0, glow = 1}: {cell?: number; start?: number; glow?: number}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const size = markSize(cell);
  const settled = spring({frame: frame - start - 22, fps, config: {damping: 200}});
  const k = 760 / size;
  return (
    <svg
      width={size}
      height={size}
      viewBox="253 266 760 760"
      style={{flexShrink: 0, overflow: 'visible', filter: `drop-shadow(0 0 ${(24 + settled * 20) * glow}px rgba(161,155,253,${(0.25 + settled * 0.3) * glow}))`}}
    >
      {PIECES.map((p, i) => {
        const t = spring({frame: frame - start - i * 1.6, fps, config: {damping: 16, mass: 0.6}});
        const sx = (rand(i + 1) - 0.5) * 900 * k;
        const sy = (rand(i + 7) - 0.5) * 600 * k;
        const style = {
          opacity: Math.min(1, t * 1.5),
          transform: `translate(${sx * (1 - t)}px, ${sy * (1 - t)}px) rotate(${(1 - t) * 90}deg)`,
          transformBox: 'fill-box' as const,
          transformOrigin: 'center',
        };
        return p.circle ? (
          <circle key={i} cx={p.circle[0]} cy={p.circle[1]} r={p.circle[2]} fill={p.fill} style={style} />
        ) : (
          <path
            key={i}
            d={p.d}
            fill={p.stroke && !p.cut ? 'none' : p.fill}
            stroke={p.stroke}
            strokeWidth={p.sw}
            strokeLinejoin="round"
            style={style}
          />
        );
      })}
    </svg>
  );
};
