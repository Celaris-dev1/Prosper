"""
routes/payments_admin.py — Prosper 3.09 Admin Dashboard
=========================================================
GET /payments/admin  → fully self-contained HTML admin dashboard

All data is fetched client-side via JS against /payments/pins.
Authentication: the browser stores PROSPER_SECRET_KEY in localStorage
after a one-time login — no server session required.

Features:
  • Login screen (secret stored in localStorage)
  • Stats bar: Active / Failed / Revoked / MRR estimate
  • Filter tabs: All / Active / Failed / Revoked
  • Live search by PIN or email
  • Table: PIN, Email, Tier, Seats, Status, Created, Actions
  • Revoke button (POST /payments/pins/revoke/{pin})
  • Copy-PIN button
  • Logout
"""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["3.09. Admin Dashboard"])

_ADMIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Prosper Admin</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#0a0a0f;color:#e5e7eb;font-family:Inter,system-ui,sans-serif;min-height:100vh}
a{color:#6366f1;text-decoration:none}
button{cursor:pointer;border:none;font-family:inherit}

/* ── Login ── */
#login-screen{display:none;position:fixed;inset:0;background:#0a0a0f;
  align-items:center;justify-content:center;z-index:100}
.login-card{background:#111827;border:1px solid #1f2937;border-radius:18px;
  padding:48px;width:100%;max-width:420px;text-align:center}
.login-card h1{font-size:1.5rem;margin-bottom:8px;color:#a78bfa}
.login-card p{color:#6b7280;font-size:.9rem;margin-bottom:28px}
.login-card input{width:100%;background:#0d1117;border:1px solid #374151;
  border-radius:10px;color:#e5e7eb;font-family:monospace;font-size:.95rem;
  padding:12px 14px;outline:none;transition:border .2s}
.login-card input:focus{border-color:#6366f1}
.login-card .btn-login{width:100%;margin-top:14px;padding:12px;
  background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;
  font-size:1rem;font-weight:600;border-radius:10px;transition:opacity .15s}
.login-card .btn-login:hover{opacity:.88}
.login-card .err{color:#f87171;font-size:.82rem;margin-top:10px;min-height:18px}

/* ── Layout ── */
#app{display:none}
.topbar{background:#111827;border-bottom:1px solid #1f2937;
  padding:14px 24px;display:flex;align-items:center;justify-content:space-between}
.topbar .brand{font-size:1rem;font-weight:700;color:#a78bfa;letter-spacing:.03em}
.topbar .right{display:flex;align-items:center;gap:12px}
.btn-logout{background:#1f2937;color:#9ca3af;padding:6px 14px;
  border-radius:8px;font-size:.82rem;transition:background .15s}
.btn-logout:hover{background:#374151;color:#e5e7eb}

.main{padding:24px;max-width:1280px;margin:0 auto}

/* ── Stats ── */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
  gap:12px;margin-bottom:24px}
.stat{background:#111827;border:1px solid #1f2937;border-radius:14px;
  padding:18px 20px}
.stat .label{font-size:.75rem;color:#6b7280;text-transform:uppercase;
  letter-spacing:.06em;margin-bottom:6px}
.stat .value{font-size:1.75rem;font-weight:700;color:#e5e7eb}
.stat.active .value{color:#34d399}
.stat.failed .value{color:#fbbf24}
.stat.revoked .value{color:#f87171}
.stat.mrr .value{color:#a78bfa}

/* ── Toolbar ── */
.toolbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:18px}
.filters{display:flex;gap:6px}
.filter-btn{background:#1f2937;color:#9ca3af;padding:6px 16px;
  border-radius:999px;font-size:.82rem;transition:all .15s}
.filter-btn.active{background:#6366f1;color:#fff}
.filter-btn:hover:not(.active){background:#374151;color:#e5e7eb}
.search-wrap{margin-left:auto}
.search{background:#1f2937;border:1px solid #374151;border-radius:10px;
  color:#e5e7eb;font-size:.85rem;padding:8px 14px;outline:none;
  width:220px;transition:border .2s}
.search:focus{border-color:#6366f1}

/* ── Table ── */
.table-wrap{background:#111827;border:1px solid #1f2937;border-radius:14px;overflow:hidden}
table{width:100%;border-collapse:collapse;font-size:.84rem}
thead tr{background:#0d1117}
th{padding:12px 16px;text-align:left;color:#6b7280;font-weight:500;
  font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;
  border-bottom:1px solid #1f2937}
td{padding:12px 16px;border-bottom:1px solid #111827;vertical-align:middle}
tr:last-child td{border-bottom:none}
tr:hover td{background:#0d1117}

.pin-code{font-family:monospace;color:#a78bfa;font-size:.9rem;letter-spacing:.04em}
.tier-badge{display:inline-block;padding:2px 10px;border-radius:999px;
  font-size:.72rem;font-weight:600;text-transform:capitalize}
.tier-solo{background:#1e1b4b;color:#818cf8}
.tier-team{background:#064e3b;color:#34d399}
.tier-studio{background:#422006;color:#fb923c}
.tier-agency{background:#4c1d95;color:#c4b5fd}

.status-badge{display:inline-flex;align-items:center;gap:5px;
  padding:3px 10px;border-radius:999px;font-size:.76rem;font-weight:500}
.status-active{background:#052e16;color:#4ade80}
.status-failed{background:#451a03;color:#fbbf24}
.status-revoked{background:#1f0c0c;color:#f87171}

.actions{display:flex;gap:6px}
.btn-copy{background:#1f2937;color:#9ca3af;padding:4px 10px;
  border-radius:7px;font-size:.75rem;transition:all .15s}
.btn-copy:hover{background:#374151;color:#e5e7eb}
.btn-revoke{background:#7f1d1d;color:#fca5a5;padding:4px 10px;
  border-radius:7px;font-size:.75rem;transition:all .15s}
.btn-revoke:hover{background:#991b1b;color:#fff}
.btn-disabled{background:#1f2937;color:#374151;padding:4px 10px;
  border-radius:7px;font-size:.75rem;cursor:default}

.empty{padding:48px;text-align:center;color:#6b7280}

/* ── Toast ── */
.toast{position:fixed;bottom:24px;right:24px;background:#111827;
  border:1px solid #1f2937;border-radius:12px;padding:12px 18px;
  font-size:.85rem;color:#e5e7eb;transform:translateY(80px);opacity:0;
  transition:all .3s;pointer-events:none;z-index:200}
.toast.show{transform:translateY(0);opacity:1}
.toast.ok{border-color:#065f46;color:#34d399}
.toast.err{border-color:#7f1d1d;color:#f87171}

@media(max-width:640px){
  .main{padding:12px}
  .search{width:100%}
  .topbar{padding:10px 14px}
  th:nth-child(3),td:nth-child(3),
  th:nth-child(4),td:nth-child(4){display:none}
}
</style>
</head>
<body>

<!-- ── Login ───────────────────────────────────────────────── -->
<div id="login-screen">
  <div class="login-card">
    <div style="font-size:2.2rem;margin-bottom:12px">🔐</div>
    <h1>Prosper Admin</h1>
    <p>Enter your PROSPER_SECRET_KEY to access the dashboard.</p>
    <input id="secret-input" type="password" placeholder="Paste your secret key…"
      autocomplete="current-password" spellcheck="false">
    <button class="btn-login" onclick="doLogin()">Sign In</button>
    <div class="err" id="login-err"></div>
  </div>
</div>

<!-- ── App ─────────────────────────────────────────────────── -->
<div id="app">
  <div class="topbar">
    <span class="brand">⬡ Prosper Admin</span>
    <div class="right">
      <span id="customer-count" style="color:#6b7280;font-size:.82rem"></span>
      <button class="btn-logout" onclick="logout()">Logout</button>
    </div>
  </div>

  <div class="main">
    <!-- Stats -->
    <div class="stats">
      <div class="stat active"><div class="label">Active</div><div class="value" id="stat-active">—</div></div>
      <div class="stat failed"><div class="label">Payment Failed</div><div class="value" id="stat-failed">—</div></div>
      <div class="stat revoked"><div class="label">Revoked</div><div class="value" id="stat-revoked">—</div></div>
      <div class="stat mrr"><div class="label">MRR Estimate</div><div class="value" id="stat-mrr">—</div></div>
    </div>

    <!-- Toolbar -->
    <div class="toolbar">
      <div class="filters">
        <button class="filter-btn active" data-filter="all"    onclick="setFilter('all',this)">All</button>
        <button class="filter-btn"        data-filter="active" onclick="setFilter('active',this)">Active</button>
        <button class="filter-btn"        data-filter="failed" onclick="setFilter('failed',this)">Failed</button>
        <button class="filter-btn"        data-filter="revoked"onclick="setFilter('revoked',this)">Revoked</button>
      </div>
      <div class="search-wrap">
        <input class="search" id="search-input" placeholder="Search PIN or email…"
          oninput="renderTable()" type="search">
      </div>
    </div>

    <!-- Table -->
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>PIN</th>
            <th>Email</th>
            <th>Tier</th>
            <th>Seats</th>
            <th>Status</th>
            <th>Created</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="pins-tbody">
          <tr><td colspan="7" class="empty">Loading…</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- Toast -->
<div class="toast" id="toast"></div>

<script>
// ── State ───────────────────────────────────────────────────────────────────
let _allPins  = [];
let _filter   = 'all';
const TIER_PRICES = {solo:49, team:249, studio:749, agency:1999};

// ── Auth ────────────────────────────────────────────────────────────────────
function getSecret() { return localStorage.getItem('prosper_admin_secret') || ''; }

async function doLogin() {
  const secret = document.getElementById('secret-input').value.trim();
  if (!secret) { setLoginErr('Please enter your secret key.'); return; }
  setLoginErr('');
  // Quick validation — hit /payments/pins
  try {
    const resp = await fetch('/payments/pins', {
      headers: {'X-Prosper-Secret': secret}
    });
    if (resp.status === 401) { setLoginErr('Invalid secret key.'); return; }
    localStorage.setItem('prosper_admin_secret', secret);
    boot();
  } catch(e) {
    setLoginErr('Could not reach the server. Try again.');
  }
}

function setLoginErr(msg) {
  document.getElementById('login-err').textContent = msg;
}

function logout() {
  localStorage.removeItem('prosper_admin_secret');
  location.reload();
}

// Enter key in login
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('secret-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') doLogin();
  });
});

// ── Boot ─────────────────────────────────────────────────────────────────────
function boot() {
  const secret = getSecret();
  if (!secret) {
    document.getElementById('login-screen').style.display = 'flex';
    document.getElementById('app').style.display = 'none';
  } else {
    document.getElementById('login-screen').style.display = 'none';
    document.getElementById('app').style.display = 'block';
    loadPins();
  }
}

// ── Data ─────────────────────────────────────────────────────────────────────
async function loadPins() {
  try {
    const resp = await fetch('/payments/pins', {
      headers: {'X-Prosper-Secret': getSecret()}
    });
    if (resp.status === 401) { logout(); return; }
    const data = await resp.json();
    _allPins = data.pins || [];
    renderStats();
    renderTable();
    document.getElementById('customer-count').textContent =
      _allPins.length + ' license' + (_allPins.length !== 1 ? 's' : '');
  } catch(e) {
    showToast('Failed to load PINs: ' + e.message, 'err');
  }
}

// ── Stats ────────────────────────────────────────────────────────────────────
function renderStats() {
  const active  = _allPins.filter(p => !p.revoked && !p.payment_failed).length;
  const failed  = _allPins.filter(p => p.payment_failed && !p.revoked).length;
  const revoked = _allPins.filter(p => p.revoked).length;
  const mrr     = _allPins
    .filter(p => !p.revoked)
    .reduce((s, p) => s + (TIER_PRICES[p.tier] || 0), 0);

  document.getElementById('stat-active').textContent  = active;
  document.getElementById('stat-failed').textContent  = failed;
  document.getElementById('stat-revoked').textContent = revoked;
  document.getElementById('stat-mrr').textContent     = '$' + mrr.toLocaleString();
}

// ── Table ────────────────────────────────────────────────────────────────────
function setFilter(f, btn) {
  _filter = f;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderTable();
}

function renderTable() {
  const q  = (document.getElementById('search-input').value || '').toLowerCase();
  let pins = _allPins;

  // Filter
  if (_filter === 'active')  pins = pins.filter(p => !p.revoked && !p.payment_failed);
  if (_filter === 'failed')  pins = pins.filter(p => p.payment_failed && !p.revoked);
  if (_filter === 'revoked') pins = pins.filter(p => p.revoked);

  // Search
  if (q) pins = pins.filter(p =>
    (p.pin || '').toLowerCase().includes(q) ||
    (p.customer_email || '').toLowerCase().includes(q)
  );

  const tbody = document.getElementById('pins-tbody');
  if (!pins.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty">No licenses found.</td></tr>';
    return;
  }

  tbody.innerHTML = pins.map(p => {
    const status   = p.revoked ? 'revoked' : p.payment_failed ? 'failed' : 'active';
    const sLabel   = status === 'active' ? '✅ Active' : status === 'failed' ? '⚠️ Failed' : '🚫 Revoked';
    const created  = p.created_at ? new Date(p.created_at * 1000).toLocaleDateString() : '—';
    const tier     = p.tier || 'unknown';
    const revokeBtn = p.revoked
      ? '<button class="btn-disabled">Revoked</button>'
      : '<button class="btn-revoke" onclick="revokePin(\''+escHtml(p.pin)+'\')">Revoke</button>';
    return '<tr>' +
      '<td><span class="pin-code">'+escHtml(p.pin)+'</span></td>' +
      '<td style="color:#9ca3af;max-width:180px;overflow:hidden;text-overflow:ellipsis">'+escHtml(p.customer_email||'—')+'</td>' +
      '<td><span class="tier-badge tier-'+escHtml(tier)+'">'+escHtml(tier)+'</span></td>' +
      '<td style="color:#6b7280">'+escHtml(String(p.seats||1))+'</td>' +
      '<td><span class="status-badge status-'+status+'">'+sLabel+'</span></td>' +
      '<td style="color:#6b7280;font-size:.8rem">'+created+'</td>' +
      '<td><div class="actions">' +
        '<button class="btn-copy" onclick="copyPin(\''+escHtml(p.pin)+'\')">Copy</button>' +
        revokeBtn +
      '</div></td>' +
    '</tr>';
  }).join('');
}

// ── Actions ──────────────────────────────────────────────────────────────────
async function revokePin(pin) {
  if (!confirm('Revoke PIN ' + pin + '?\\n\\nThe customer will lose access after their grace period.')) return;
  try {
    const resp = await fetch('/payments/pins/revoke/' + encodeURIComponent(pin), {
      method: 'POST',
      headers: {'X-Prosper-Secret': getSecret()}
    });
    if (!resp.ok) throw new Error('Server returned ' + resp.status);
    showToast('PIN ' + pin + ' revoked.', 'ok');
    await loadPins();
  } catch(e) {
    showToast('Revoke failed: ' + e.message, 'err');
  }
}

function copyPin(pin) {
  navigator.clipboard.writeText(pin).then(() => {
    showToast('Copied: ' + pin, 'ok');
  }).catch(() => {
    prompt('Copy PIN:', pin);
  });
}

// ── Helpers ──────────────────────────────────────────────────────────────────
function escHtml(s) {
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;')
    .replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
}

let _toastTimer = null;
function showToast(msg, type) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className   = 'toast show ' + (type || '');
  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => { el.className = 'toast'; }, 3200);
}

// ── Init ─────────────────────────────────────────────────────────────────────
boot();
</script>
</body>
</html>"""


@router.get("/payments/admin", response_class=HTMLResponse, include_in_schema=False)
async def payments_admin():
    """
    Admin dashboard — PIN management, subscription status, MRR.
    Protected by client-side secret (stored in localStorage).
    """
    return HTMLResponse(_ADMIN_HTML)
