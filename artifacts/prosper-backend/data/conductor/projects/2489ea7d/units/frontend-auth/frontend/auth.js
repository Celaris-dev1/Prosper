// Auth frontend logic - handles login/register, token storage, redirect
// Uses Authorization header for JWT; no cookies to avoid CSRF.

const API_BASE = '/api/auth'; // Adjust to backend URL in production

// Escape user input to prevent XSS in DOM
function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
}

function showError(message) {
    const errorEl = document.getElementById('error-message');
    errorEl.textContent = escapeHtml(message);
    errorEl.style.display = 'block';
}

function clearError() {
    const errorEl = document.getElementById('error-message');
    errorEl.textContent = '';
    errorEl.style.display = 'none';
}

function validateInputs(username, password) {
    const usernameRegex = /^[a-zA-Z0-9_]{3,20}$/;
    if (!usernameRegex.test(username)) {
        return 'Username must be 3-20 alphanumeric characters or underscore.';
    }
    if (password.length < 8 || password.length > 72) {
        return 'Password must be between 8 and 72 characters.';
    }
    return null;
}

async function submitAuth(action) {
    clearError();
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;

    const validationError = validateInputs(username, password);
    if (validationError) {
        showError(validationError);
        return;
    }

    const endpoint = action === 'login' ? '/login' : '/register';
    const url = `${API_BASE}${endpoint}`;

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ username, password }),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || 'Authentication failed. Please try again.');
        }

        const data = await response.json();
        // Store JWT token in localStorage (secure enough for game client)
        localStorage.setItem('authToken', data.token);
        // Redirect to game client
        window.location.href = '/game.html';
    } catch (error) {
        showError(error.message);
    }
}

// Event listeners
document.getElementById('login-btn').addEventListener('click', () => submitAuth('login'));
document.getElementById('register-btn').addEventListener('click', () => submitAuth('register'));

// Allow Enter key to submit login
document.getElementById('password').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
        submitAuth('login');
    }
});