// API client for the coin collector game.
// All endpoints are relative to the backend URL.
// The backend URL is configured via window.API_BASE_URL (set in index.html) or defaults to localhost:8000.

const API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';

// Helper to get JWT token from localStorage (set after login)
function getToken() {
  return localStorage.getItem('token');
}

// Generic request wrapper with error handling and token injection.
async function request(endpoint, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers
  };
  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers
  });

  if (!response.ok) {
    let errorMessage = `Request failed: ${response.status}`;
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorMessage;
    } catch (e) {
      // ignore parse error
    }
    throw new Error(errorMessage);
  }

  // Return raw response for status checking, or parse JSON if content-type is json
  const contentType = response.headers.get('content-type');
  if (contentType && contentType.includes('application/json')) {
    return response.json();
  }
  return response;
}

// Auth endpoints
export async function login(username, password) {
  const data = await request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password })
  });
  // Expect { access_token: "..." } from backend
  if (data.access_token) {
    localStorage.setItem('token', data.access_token);
  }
  return data;
}

export async function logout() {
  localStorage.removeItem('token');
}

// Game endpoints
export async function getGameState() {
  return request('/game/state');
}

export async function movePlayer(direction) {
  return request('/game/move', {
    method: 'POST',
    body: JSON.stringify({ direction })
  });
}

export async function collectCoin(coinId) {
  return request('/game/collect', {
    method: 'POST',
    body: JSON.stringify({ coin_id: coinId })
  });
}

export async function resetGame() {
  return request('/game/reset', {
    method: 'POST'
  });
}