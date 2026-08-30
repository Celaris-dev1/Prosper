// Auth page logic - handles login/register, token storage, and redirect
(function() {
  'use strict';

  const API_BASE = '/api'; // Adjust to your backend base URL

  // DOM elements
  const loginTab = document.getElementById('loginTab');
  const registerTab = document.getElementById('registerTab');
  const authForm = document.getElementById('authForm');
  const usernameInput = document.getElementById('username');
  const passwordInput = document.getElementById('password');
  const submitBtn = document.getElementById('submitBtn');
  const errorMsg = document.getElementById('errorMsg');

  let mode = 'login'; // 'login' or 'register'

  // Switch tabs
  function setMode(newMode) {
    mode = newMode;
    if (mode === 'login') {
      loginTab.classList.add('active');
      registerTab.classList.remove('active');
      submitBtn.textContent = 'Login';
    } else {
      registerTab.classList.add('active');
      loginTab.classList.remove('active');
      submitBtn.textContent = 'Register';
    }
    errorMsg.classList.add('hidden');
    authForm.reset();
  }

  loginTab.addEventListener('click', () => setMode('login'));
  registerTab.addEventListener('click', () => setMode('register'));

  // Input sanitisation (basic XSS prevention)
  function sanitise(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  // Show error
  function showError(msg) {
    errorMsg.textContent = msg;
    errorMsg.classList.remove('hidden');
  }

  // Handle form submission
  authForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorMsg.classList.add('hidden');

    const username = usernameInput.value.trim();
    const password = passwordInput.value;

    // Client-side validation (mirrors HTML attributes)
    if (!username || !password) {
      showError('Please fill in all fields.');
      return;
    }
    if (!/^[a-zA-Z0-9_]{3,20}$/.test(username)) {
      showError('Username must be 3-20 characters (letters, numbers, underscore).');
      return;
    }
    if (password.length < 6 || password.length > 64) {
      showError('Password must be 6-64 characters.');
      return;
    }

    // Sanitise username for display in error messages (not sent raw)
    const cleanUsername = sanitise(username);

    const endpoint = mode === 'login' ? '/auth/login' : '/auth/register';
    const url = API_BASE + endpoint;

    // Disable button to prevent double submission
    submitBtn.disabled = true;
    submitBtn.textContent = 'Processing...';

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ username: cleanUsername, password })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || 'Authentication failed');
      }

      // Store token in localStorage (or sessionStorage for session-only)
      if (data.token) {
        localStorage.setItem('auth_token', data.token);
        // Also store user info if provided
        if (data.user) {
          localStorage.setItem('user', JSON.stringify(data.user));
        }
        // Redirect to the game client
        window.location.href = '/game.html';
      } else {
        throw new Error('No token received');
      }
    } catch (error) {
      showError(error.message);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = mode === 'login' ? 'Login' : 'Register';
    }
  });

  // Check if already logged in and redirect
  if (localStorage.getItem('auth_token')) {
    window.location.replace('/game.html');
  }
})();