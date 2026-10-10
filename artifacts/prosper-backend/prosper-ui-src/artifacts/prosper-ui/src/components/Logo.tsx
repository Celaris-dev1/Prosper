/**
 * Prosper mark: a pixel "P" whose bowl is a play triangle (build it, then play it). Eight by eight pixels so it stays sharp at 16px.
 * The tip pixel is the one spot of green. The same artwork is public/favicon.svg and is inlined in the setup page.
 */
const CELLS: [number, number][] = [
  [1, 1], [1, 2], [1, 3], [1, 4], [1, 5], [1, 6],
  [2, 1], [2, 2], [2, 3], [2, 4], [2, 5], [2, 6],
  [3, 1], [3, 2], [4, 2], [3, 3], [4, 3], [3, 4], [4, 4], [3, 5],
];

export function LogoMark({ size = 32, className }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" shapeRendering="crispEdges" className={className} role="img" aria-label="Prosper">
      <defs>
        <linearGradient id="prosper-mark-bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#3b82f6" />
          <stop offset="1" stopColor="#6d28d9" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="8" fill="url(#prosper-mark-bg)" />
      <g fill="#fff">
        {CELLS.map(([x, y]) => <rect key={`${x}-${y}`} x={4 + 3 * x} y={4 + 3 * y} width="3" height="3" />)}
      </g>
      <rect x={4 + 3 * 5} y={4 + 3 * 3} width="3" height="3" fill="#4ade80" />
    </svg>
  );
}

export function Logo({ size = 28, className = "" }: { size?: number; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <LogoMark size={size} />
      <span className="text-[17px] font-semibold tracking-tight text-foreground">Prosper</span>
    </span>
  );
}
