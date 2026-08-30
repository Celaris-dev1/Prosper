// API client for the Snake Eater backend.
// Reads the base URL from window.API_BASE_URL (set in index.html before this module loads).

const API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';

/**
 * Fetch the list of high scores from the backend.
 * @returns {Promise<Array<{score: number, player_name: string}>>}
 */
export async function fetchHighScores() {
  const res = await fetch(`${API_BASE_URL}/api/scores`);
  if (!res.ok) {
    throw new Error(`Failed to fetch high scores: HTTP ${res.status}`);
  }
  const data = await res.json();
  return Array.isArray(data) ? data : (data.scores || []);
}

/**
 * Submit a score to the backend.
 * @param {number} score
 * @param {string} playerName
 * @returns {Promise<Object>}
 */
export async function submitScore(score, playerName) {
  const res = await fetch(`${API_BASE_URL}/api/scores`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      score: Number(score),
      player_name: String(playerName || 'Anonymous').slice(0, 20)
    })
  });
  if (!res.ok) {
    throw new Error(`Failed to submit score: HTTP ${res.status}`);
  }
  return res.json();
}