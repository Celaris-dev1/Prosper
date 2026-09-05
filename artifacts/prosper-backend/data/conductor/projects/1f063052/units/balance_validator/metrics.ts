export interface Stats {
  mean: number;
  median: number;
  stdDev: number;
  min: number;
  max: number;
}

export function computeStats(values: number[]): Stats {
  if (values.length === 0) {
    return { mean: 0, median: 0, stdDev: 0, min: 0, max: 0 };
  }
  const sorted = [...values].sort((a, b) => a - b);
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  const median = sorted.length % 2 === 0
    ? (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2
    : sorted[Math.floor(sorted.length / 2)];
  const variance = values.reduce((sum, v) => sum + (v - mean) ** 2, 0) / values.length;
  const stdDev = Math.sqrt(variance);
  return {
    mean,
    median,
    stdDev,
    min: sorted[0],
    max: sorted[sorted.length - 1]
  };
}

export function findOutliers(values: number[], threshold: number = 2.5): number[] {
  const stats = computeStats(values);
  const lower = stats.mean - threshold * stats.stdDev;
  const upper = stats.mean + threshold * stats.stdDev;
  return values.filter(v => v < lower || v > upper);
}