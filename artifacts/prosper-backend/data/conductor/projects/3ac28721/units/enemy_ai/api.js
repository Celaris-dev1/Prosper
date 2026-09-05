/**
 * API client with authentication and rate limiting.
 * All API calls must go through this module.
 */

const DEFAULT_BASE_URL = 'http://localhost:8000';
const TOKEN_KEY = 'auth_token';
const RATE_LIMIT_MAX = 10;        // max requests per window
const RATE_LIMIT_WINDOW_MS = 1000; // 1 second window

class ApiClient {
  constructor() {
    this.baseUrl = window.API_BASE_URL || DEFAULT_BASE_URL;
    this.token = localStorage.getItem(TOKEN_KEY) || '';
    this.rateLimitTokens = RATE_LIMIT_MAX;
    this.lastRefill = Date.now();
  }

  /**
   * Refill rate limit tokens based on elapsed time.
   */
  _refillTokens() {
    const now = Date.now();
    const elapsed = now - this.lastRefill;
    const refill = Math.floor(elapsed / RATE_LIMIT_WINDOW_MS) * RATE_LIMIT_MAX;
    if (refill > 0) {
      this.rateLimitTokens = Math.min(RATE_LIMIT_MAX, this.rateLimitTokens + refill);
      this.lastRefill = now;
    }
  }

  /**
   * Check if a request is allowed under the rate limit.
   * @returns {boolean}
   */
  _allowRequest() {
    this._refillTokens();
    if (this.rateLimitTokens > 0) {
      this.rateLimitTokens--;
      return true;
    }
    return false;
  }

  /**
   * Set the authentication token.
   * @param {string} token
   */
  setToken(token) {
    this.token = token;
    localStorage.setItem(TOKEN_KEY, token);
  }

  /**
   * Clear the authentication token.
   */
  clearToken() {
    this.token = '';
    localStorage.removeItem(TOKEN_KEY);
  }

  /**
   * Perform a fetch request with auth and rate limiting.
   * @param {string} path - API endpoint path (e.g., '/enemies')
   * @param {object} options - fetch options (method, body, etc.)
   * @returns {Promise<Response>}
   */
  async request(path, options = {}) {
    if (!this._allowRequest()) {
      throw new Error('Rate limit exceeded. Please try again later.');
    }

    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    const url = `${this.baseUrl}${path}`;
    const response = await fetch(url, {
      ...options,
      headers
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.message || `Request failed with status ${response.status}`);
    }

    return response;
  }

  /**
   * Convenience method for GET requests.
   */
  async get(path) {
    return this.request(path, { method: 'GET' });
  }

  /**
   * Convenience method for POST requests.
   */
  async post(path, body) {
    return this.request(path, {
      method: 'POST',
      body: JSON.stringify(body)
    });
  }

  /**
   * Convenience method for PUT requests.
   */
  async put(path, body) {
    return this.request(path, {
      method: 'PUT',
      body: JSON.stringify(body)
    });
  }

  /**
   * Convenience method for DELETE requests.
   */
  async delete(path) {
    return this.request(path, { method: 'DELETE' });
  }
}

// Singleton instance
const api = new ApiClient();
export default api;