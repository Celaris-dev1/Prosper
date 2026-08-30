// Thin API wrapper. Reads window.API_BASE_URL (set in index.html before this
// module loads) and falls back to a local dev origin. No credentials are sent;
// this unit is client-only and exposes no server endpoints of its own.
const API_BASE_URL =
  (typeof window !== 'undefined' && window.API_BASE_URL) || 'http://localhost:8000';

/**
 * Perform a JSON fetch against the backend origin.
 * @param {string} path - API path, e.g. "/api/v1/health"
 * @param {RequestInit} [options] - fetch options (method, body, headers, ...)
 * @returns {Promise<any>} parsed JSON response
 */
export async function apiFetch(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {})
  };
  const response = await fetch(url, { ...options, headers });
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

/**
 * @returns {string} the configured backend base URL
 */
export function getApiBaseUrl() {
  return API_BASE_URL;
}