/**
 * API client for score submission.
 * Reads window.API_BASE_URL set in index.html.
 */
export async function submitScore(score: number): Promise<void> {
  const baseUrl = window.API_BASE_URL || 'http://localhost:8000';
  try {
    await fetch(`${baseUrl}/api/score`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ score })
    });
  } catch (err) {
    // Silently ignore network errors; game continues offline
    console.warn('Score submission failed:', err);
  }
}