/**
 * Stats summary for endgame screens (game over / victory).
 * Pure, testable logic: sanitizes raw run stats and formats display lines.
 */

export interface RunStats {
  waveReached: number;
  totalWaves: number;
  kills: number;
  gold: number;
  lives: number;
  score: number;
}

export interface StatsSummaryLine {
  label: string;
  value: string;
}

export interface StatsSummary {
  headline: string;
  headlineColor: string;
  lines: StatsSummaryLine[];
  victory: boolean;
}

const TITLE_COLOR = '#ffe47a';
const DANGER_COLOR = '#ff8a8a';

function safeInt(value: unknown, fallback: number): number {
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n) ? Math.max(0, Math.floor(n)) : fallback;
}

/** Sanitize arbitrary (possibly untrusted) run data into a valid RunStats. */
export function sanitizeRunStats(raw: unknown): RunStats {
  const src = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
  const totalWaves = Math.max(1, safeInt(src.totalWaves, 1));
  return {
    waveReached: Math.min(safeInt(src.waveReached, 0), totalWaves),
    totalWaves,
    kills: safeInt(src.kills, 0),
    gold: safeInt(src.gold, 0),
    lives: safeInt(src.lives, 0),
    score: safeInt(src.score, 0),
  };
}

/** Build the display summary for an endgame screen. */
export function buildStatsSummary(rawStats: unknown, victory: boolean): StatsSummary {
  const s = sanitizeRunStats(rawStats);
  const headline = victory
    ? 'VICTORY! THE KEEP STANDS'
    : 'THE KEEP HAS FALLEN';
  return {
    headline,
    headlineColor: victory ? TITLE_COLOR : DANGER_COLOR,
    victory,
    lines: [
      { label: 'Wave Reached', value: `${s.waveReached} / ${s.totalWaves}` },
      { label: 'Enemies Slain', value: String(s.kills) },
      { label: 'Gold Remaining', value: String(s.gold) },
      { label: 'Lives Left', value: String(s.lives) },
      { label: 'Final Score', value: String(s.score) },
    ],
  };
}

/** Render summary lines as a single monospaced block (used by tests). */
export function formatStatsSummary(summary: StatsSummary): string {
  const body = summary.lines
    .map((l) => `${l.label}: ${l.value}`)
    .join('\n');
  return `${summary.headline}\n${body}`;
}