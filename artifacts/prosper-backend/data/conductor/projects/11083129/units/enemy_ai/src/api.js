// Minimal API helper for the Aetherfall Chronicles client.
// Reads window.API_BASE_URL (set in index.html before this module loads).

const API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';

export function apiBaseUrl() {
  return API_BASE_URL;
}

/**
 * Fetch JSON from the backend. Relative paths are resolved against
 * API_BASE_URL; absolute URLs pass through untouched.
 *
 * @param {string} path
 * @param {RequestInit} [options]
 * @returns {Promise<any>}
 */
export async function apiFetch(path, options = {}) {
  const url = path.startsWith('http') ? path : `${API_BASE_URL}${path}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  const response = await fetch(url, { ...options, headers });
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
  }
  return response.json();
}