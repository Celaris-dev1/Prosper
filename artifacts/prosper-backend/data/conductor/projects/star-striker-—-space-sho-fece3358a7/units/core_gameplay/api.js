// API helper module – reads base URL from window.API_BASE_URL
const API_BASE = window.API_BASE_URL || 'http://localhost:8000';

/**
 * Fetch high scores from the backend.
 * @returns {Promise<Array>} Array of score objects.
 */
export async function getHighScores() {
  try {
    const response = await fetch(`${API_BASE}/api/scores`);
    if (!response.ok) throw new Error('Failed to fetch scores');
    return await response.json();
  } catch (error) {
    console.error('API error:', error);
    return [];
  }
}

/**
 * Submit a score to the backend.
 * @param {number} score - The player's score.
 * @param {string} playerName - Optional player name.
 * @returns {Promise<Object>} Server response.
 */
export async function submitScore(score, playerName = 'Player') {
  try {
    const response = await fetch(`${API_BASE}/api/scores`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ score, playerName })
    });
    if (!response.ok) throw new Error('Failed to submit score');
    return await response.json();
  } catch (error) {
    console.error('API error:', error);
    return null;
  }
}