/* discovery control panel — orange swirl edition */
const $ = (id) => document.getElementById(id);
let currentResearch = null;
let ws = null;

// ---- tabs -------------------------------------------------------------------
document.querySelectorAll('[data-tab]').forEach((el) => {
  el.addEventListener('click', (e) => {
    if (el.tagName === 'A') e.preventDefault();
    switchTab(el.dataset.tab);
  });
});
function switchTab(name) {
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t.id === 'tab-' + name));
  document.querySelectorAll('.nav-link').forEach((l) => l.classList.toggle('active', l.dataset.tab === name));
}
$('navNew').onclick = () => { switchTab('dashboard'); $('seeds').focus(); };
$('heroStart').onclick = () => $('seeds').focus();

// ---- health + stats -----------------------------------------------------------
async function refreshHealth() {
  try {
    const j = await fetch('/health').then((r) => r.json());
    $('health').textContent = j.ok ? '● online' : '● redis down';
    $('health').className = 'health ' + (j.ok ? 'ok' : 'bad');
  } catch {
    $('health').textContent = '● offline';
    $('health').className = 'health bad';
  }
}
async function refreshStats() {
  try {
    const s = await fetch('/stats').then((r) => r.json());
    $('stPages').innerHTML = fmt(s.pages) + '<span>+</span>';
    $('stBranches').innerHTML = fmt(s.branches) + '<span>+</span>';
    $('stMemory').innerHTML = fmt(s.memoryPoints) + '<span>+</span>';
    $('stRunning').textContent = s.running;
  } catch { /* offline */ }
}
function fmt(n) {
  if (n >= 1000000) return (n / 1000000).toFixed(1) + 'm';
  if (n >= 1000) return (n / 1000).toFixed(1) + 'k';
  return String(n);
}
setInterval(refreshHealth, 5000);
setInterval(refreshStats, 4000);
refreshHealth();
refreshStats();

// ---- research list --------------------------------------------------------------
async function loadResearches() {
  try {
    const list = await fetch('/researches').then((r) => r.json());
    $('listCount').textContent = list.length + ' total';
    const el = $('researchList');
    el.innerHTML = '';
    for (const rec of list.slice().reverse()) {
      const seeds = rec.config.seedUrls.map((s) => s.replace(/^https?:\/\/(www\.)?/, '')).join(' · ');
      const div = document.createElement('div');
      div.className = 'ritem' + (rec.id === currentResearch ? ' active' : '');
      div.innerHTML = `<span class="chip ${rec.status}">${rec.status}</span>
        <span class="rid">${rec.id}</span>
        <span class="rseeds">${escapeHtml(seeds)}</span>
        <span class="rpages">${rec.stats.visited} pages</span>`;
      div.onclick = () => openResearch(rec.id);
      el.appendChild(div);
    }
  } catch { /* offline */ }
}
setInterval(loadResearches, 3000);
loadResearches();

// ---- start research ---------------------------------------------------------------
async function startResearch() {
  const raw = $('seeds').value.split('\n').map((s) => s.trim()).filter(Boolean);
  if (!raw.length) { $('seeds').focus(); return; }

  const urls = raw.filter((s) => /^https?:\/\//i.test(s));
  const isQuery = urls.length === 0;
  const body = {
    maxDepth: +$('maxDepth').value,
    maxPages: +$('maxPages').value,
    maxBranchesPerPage: +$('branches').value,
    domainDelayMs: +$('delay').value,
    respectRobots: $('robots').checked,
  };
  if (isQuery) {
    body.query = raw.join(' ');
  } else {
    body.seedUrls = urls;
  }

  const res = await fetch('/research/start', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });
  const j = await res.json();
  if (j.researchId) {
    $('seeds').value = '';
    growSeeds();
    openResearch(j.researchId);
    loadResearches();
    refreshStats();
  } else {
    alert(j.error ?? 'failed to start');
  }
}
$('startBtn').onclick = startResearch;
$('seeds').addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) startResearch();
});

// ---- detail view --------------------------------------------------------------------
async function openResearch(id) {
  currentResearch = id;
  $('detailPanel').classList.remove('hidden');
  $('detailId').textContent = id;
  $('feed').innerHTML = '';
  connectWs(id);
  await refreshDetail();
  loadResearches();
  $('detailPanel').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}
$('closeDetail').onclick = () => {
  currentResearch = null;
  $('detailPanel').classList.add('hidden');
  if (ws) { ws.close(); ws = null; }
  loadResearches();
};

async function refreshDetail() {
  if (!currentResearch) return;
  const rec = await fetch('/research/' + currentResearch).then((r) => r.json()).catch(() => null);
  if (!rec) return;
  $('detailStatus').textContent = rec.status;
  $('detailStatus').className = 'chip ' + rec.status;
  const s = rec.stats;
  $('statBar').innerHTML = [
    ['visited', s.visited], ['queued', s.queued], ['failed', s.failed],
    ['depth', s.depthReached], ['branches', s.branchesSpawned],
  ].map(([k, v]) => `<div class="dstat"><div class="v">${v}</div><div class="k">${k}</div></div>`).join('');
  const pct = Math.min(100, (s.visited / Math.max(rec.config.maxPages, 1)) * 100);
  $('progress').style.width = pct + '%';
}

function connectWs(id) {
  if (ws) { ws.close(); ws = null; }
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  ws = new WebSocket(`${proto}://${location.host}/?researchId=${id}`);
  ws.onopen = () => $('wsPulse').classList.add('live');
  ws.onclose = () => $('wsPulse').classList.remove('live');
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    addFeedEntry(msg);
    if (msg.type === 'content_scraped' || msg.type === 'page_failed') { refreshDetail(); refreshStats(); }
    if (msg.type === 'research_completed') { setTimeout(loadResearches, 400); setTimeout(refreshStats, 400); }
  };
}

function addFeedEntry(msg) {
  const feed = $('feed');
  const e = document.createElement('div');
  if (msg.type === 'content_scraped') {
    const d = msg.data;
    e.className = 'entry scraped';
    e.innerHTML = `<div class="head">
        <span class="depth">d${d.depth}</span>
        <span class="url">${escapeHtml(d.url)}</span>
        <span class="meta">${d.wordCount}w · ${d.kind}</span></div>
      <div class="title">${escapeHtml(d.title)}</div>
      <div class="snippet">${escapeHtml((d.text || '').slice(0, 180))}…</div>`;
  } else if (msg.type === 'page_failed') {
    e.className = 'entry failed';
    e.innerHTML = `<div class="head">
        <span class="depth">d${msg.data.depth}</span>
        <span class="url">${escapeHtml(msg.data.url)}</span></div>
      <div class="snippet">✗ ${escapeHtml(String(msg.data.error)).slice(0, 140)}</div>`;
  } else if (msg.type === 'research_completed') {
    e.className = 'entry event';
    e.textContent = `✔ completed — ${msg.data.stats.visited} pages · ${msg.data.reason}`;
  } else if (msg.type === 'subscribed') {
    return;
  } else {
    e.className = 'entry event';
    e.textContent = JSON.stringify(msg).slice(0, 200);
  }
  feed.prepend(e);
}

document.querySelectorAll('.detail-controls [data-act]').forEach((btn) => {
  btn.onclick = async () => {
    if (!currentResearch) return;
    await fetch(`/research/${currentResearch}/${btn.dataset.act}`, { method: 'POST' });
    refreshDetail();
    loadResearches();
  };
});

// ---- ai report -----------------------------------------------------------------
let lastReport = null;
$('reportBtn').onclick = async () => {
  if (!currentResearch) return;
  const btn = $('reportBtn');
  btn.textContent = 'synthesizing…';
  btn.disabled = true;
  try {
    const r = await fetch(`/research/${currentResearch}/report`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({}),
    }).then((r) => r.json());
    if (r.report) {
      lastReport = r.report;
      renderReport(r.report, r.cached);
    } else {
      $('reportMeta').textContent = r.error ?? 'failed';
      $('reportBox').classList.remove('hidden');
      $('reportBody').innerHTML = `<p class="hint">✗ ${escapeHtml(r.error ?? 'failed')}</p>`;
    }
  } finally {
    btn.textContent = 'generate report';
    btn.disabled = false;
  }
};

function renderReport(md, cached) {
  $('reportBox').classList.remove('hidden');
  $('reportMeta').textContent = cached ? '(cached — click again to force regenerate)' : '(fresh)';
  $('reportBody').innerHTML = renderMarkdown(md);
}
$('copyReport').onclick = () => {
  if (lastReport) navigator.clipboard.writeText(lastReport);
};
$('downloadReport').onclick = () => {
  if (!lastReport) return;
  const blob = new Blob([lastReport], { type: 'text/markdown' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `${currentResearch}-report.md`;
  a.click();
  URL.revokeObjectURL(a.href);
};

// ---- ask / chat ------------------------------------------------------------------
$('chatBtn').onclick = askQuestion;
$('chatInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') askQuestion(); });
async function askQuestion() {
  const q = $('chatInput').value.trim();
  if (!q || !currentResearch) return;
  $('chatInput').value = '';
  addChatMsg('user', q);

  const thinking = addChatMsg('assistant', '', true);
  try {
    const r = await fetch(`/research/${currentResearch}/ask`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ question: q }),
    }).then((r) => r.json());
    if (r.answer) {
      thinking.querySelector('.txt').innerHTML = renderMarkdown(r.answer);
      if (Array.isArray(r.sources) && r.sources.length) {
        const src = document.createElement('div');
        src.className = 'src';
        src.innerHTML = r.sources
          .slice(0, 6)
          .map((s, i) => `<a href="${escapeHtml(s.url)}" target="_blank" rel="noopener">[${i + 1}] ${escapeHtml(new URL(s.url).hostname)}</a>`)
          .join('');
        thinking.appendChild(src);
      }
    } else {
      thinking.querySelector('.txt').innerHTML = `<span class="hint">✗ ${escapeHtml(r.error ?? 'failed')}</span>`;
    }
  } catch (e) {
    thinking.querySelector('.txt').innerHTML = '<span class="hint">✗ network error</span>';
  }
}
function addChatMsg(role, text, pending = false) {
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.innerHTML = pending
    ? '<span class="txt thinking">thinking…</span>'
    : `<span class="txt">${role === 'user' ? escapeHtml(text) : renderMarkdown(text)}</span>`;
  $('chatLog').appendChild(div);
  $('chatLog').scrollTop = $('chatLog').scrollHeight;
  return div;
}

// ---- minimal markdown renderer -----------------------------------------------------
function renderMarkdown(md) {
  if (!md) return '';
  const esc = escapeHtml(md);
  const lines = esc.split('\n');
  let html = '';
  let inList = false;
  for (const line of lines) {
    const li = line.match(/^\s*[-*]\s+(.*)/);
    const oli = line.match(/^\s*\d+\.\s+(.*)/);
    const h = line.match(/^(#{1,4})\s+(.*)/);
    if (li || oli) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += `<li>${inline(li ? li[1] : oli[1])}</li>`;
    } else {
      if (inList) { html += '</ul>'; inList = false; }
      if (h) html += `<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`;
      else if (line.trim() === '') html += '';
      else html += `<p>${inline(line)}</p>`;
    }
  }
  if (inList) html += '</ul>';
  return html;

  function inline(s) {
    return s
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/(^|[\s(])\*(\S[^*]+?)\*/g, '$1<em>$2</em>')
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
  }
}

// ---- memory search --------------------------------------------------------------------
$('memBtn').onclick = memorySearch;
$('memQuery').addEventListener('keydown', (e) => { if (e.key === 'Enter') memorySearch(); });
async function memorySearch() {
  const q = $('memQuery').value.trim();
  if (!q) return;
  $('memResults').innerHTML = '<p class="hint">searching…</p>';
  const body = { query: q, limit: 12 };
  const scope = $('memScope').value.trim();
  if (scope) body.researchId = scope;
  const hits = await fetch('/memory/search', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  }).then((r) => r.json()).catch(() => []);
  const out = $('memResults');
  out.innerHTML = '';
  if (!Array.isArray(hits) || hits.length === 0) {
    out.innerHTML = '<p class="hint">no hits — run a research first</p>';
    return;
  }
  for (const h of hits) {
    const d = document.createElement('div');
    d.className = 'hit';
    d.innerHTML = `<div class="top">
        <div><div class="t">${escapeHtml(h.title)}</div><div class="u">${escapeHtml(h.url)}</div></div>
        <span class="rid-tag">${escapeHtml(h.researchId)}</span>
        <span class="score">${h.score.toFixed(3)}</span></div>
      <div class="s">${escapeHtml(h.snippet.slice(0, 220))}…</div>`;
    out.appendChild(d);
  }
}

// ---- utils ------------------------------------------------------------------------------------
function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// ---- research input auto-grow ----------------------------------------------------------------
// Grow the research textarea with its content instead of scrolling inside the bubble.
const growSeeds = () => {
  const el = $('seeds');
  el.style.height = 'auto';
  el.style.height = el.scrollHeight + 'px';
};
$('seeds').addEventListener('input', growSeeds);
growSeeds();
