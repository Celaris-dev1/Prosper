export const API_BASE_URL: string = window.API_BASE_URL || 'http://localhost:8000';

export interface ScoreEntry {
  player: string;
  score: number;
  timestamp: string;
}

export async function fetchHighScores(limit: number = 10): Promise<ScoreEntry[]> {
  const response = await fetch(`${API_BASE_URL}/scores?limit=${limit}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch scores: ${response.status}`);
  }
  const data = await response.json();
  // Validate basic shape
  if (!Array.isArray(data)) {
    throw new Error('Invalid scores response');
  }
  return data as ScoreEntry[];
}

export async function submitScore(player: string, score: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/scores`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ player, score })
  });
  if (!response.ok) {
    throw new Error(`Failed to submit score: ${response.status}`);
  }
}