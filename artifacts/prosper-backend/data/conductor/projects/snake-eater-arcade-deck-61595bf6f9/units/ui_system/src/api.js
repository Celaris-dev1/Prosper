// API helper – reads base URL from window.API_BASE_URL
const API_BASE = window.API_BASE_URL || 'http://localhost:8000';

export async function fetchHighScores() {
  try {
    const response = await fetch(`${API_BASE}/api/scores`);
    if (!response.ok) throw new Error('Network error');
    return await response.json();
  } catch (error) {
    console.error('Failed to fetch high scores:', error);
    return [];
  }
}

export async function submitScore(score) {
  try {
    const response = await fetch(`${API_BASE}/api/scores`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ score })
    });
    if (!response.ok) throw new Error('Network error');
    return await response.json();
  } catch (error) {
    console.error('Failed to submit score:', error);
    return null;
  }
}