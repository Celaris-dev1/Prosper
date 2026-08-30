// API Interaction Example
export function fetchScoreboard() {
  const apiUrl = `${window.API_BASE_URL || 'http://localhost:8000'}/scoreboard`;
  return fetch(apiUrl).then(response => response.json());
}