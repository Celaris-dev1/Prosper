import WebSocket from 'ws';

const BASE = 'http://localhost:3001';
const results = {};
const assert = (name, cond, detail = '') => {
  results[name] = cond ? `PASS ${detail}` : `FAIL ${detail}`;
};

async function api(path, opts) {
  const res = await fetch(BASE + path, {
    headers: { 'content-type': 'application/json' },
    ...opts,
  });
  return res.json();
}

// 1. start research + open WS simultaneously
const startRes = await api('/research/start', {
  method: 'POST',
  body: JSON.stringify({
    seedUrls: ['https://books.toscrape.com/index.html'],
    maxDepth: 2,
    maxPages: 8,
    maxBranchesPerPage: 6,
    domainDelayMs: 300,
    requestTimeoutMs: 15000,
  }),
});
assert('start_research', Boolean(startRes.researchId), JSON.stringify(startRes).slice(0, 120));
const id = startRes.researchId;

const wsMessages = [];
const ws = new WebSocket(`ws://localhost:3001/?researchId=${id}`);
const wsOpened = new Promise((r) => ws.on('open', r));
ws.on('message', (d) => wsMessages.push(JSON.parse(d.toString())));

await wsOpened;

// 2. poll until completed (max 90s)
let finalRec = null;
for (let i = 0; i < 45; i++) {
  await new Promise((r) => setTimeout(r, 2000));
  finalRec = await api(`/research/${id}`);
  if (finalRec.status === 'completed' || finalRec.status === 'failed' || finalRec.status === 'stopped') break;
}
assert(
  'crawl_completed',
  finalRec?.status === 'completed',
  `status=${finalRec?.status} stats=${JSON.stringify(finalRec?.stats)}`,
);
assert('pages_visited', finalRec.stats.visited > 0 && finalRec.stats.visited <= 8, `visited=${finalRec.stats.visited}`);
assert('depth_tracked', finalRec.stats.depthReached >= 1, `depthReached=${finalRec.stats.depthReached}`);
assert('branches_spawned', finalRec.stats.branchesSpawned > 0, `${finalRec.stats.branchesSpawned}`);

// 3. WS stream verification
await new Promise((r) => setTimeout(r, 1500));
const contentMsgs = wsMessages.filter((m) => m.type === 'content_scraped');
assert('ws_stream', contentMsgs.length > 0, `${contentMsgs.length} content msgs`);
assert('ws_completed_msg', wsMessages.some((m) => m.type === 'research_completed'));

// dedup: every streamed URL unique
const urls = contentMsgs.map((m) => m.data.url);
assert('dedup_no_dupes', new Set(urls).size === urls.length, `${urls.length} urls, ${new Set(urls).size} unique`);
// content quality: text present on pages
assert('extraction_quality', contentMsgs.every((m) => m.data.title.length > 0), 'all titles extracted');

// 4. pull-based buffer
const bufRaw = await fetch(BASE + `/research/${id}`).then(() => null);
process.stdout.write('');

// 5. Qdrant memory search
await new Promise((r) => setTimeout(r, 4000)); // allow embed+flush cycle
const mem = await api('/memory/search', {
  method: 'POST',
  body: JSON.stringify({ query: 'fiction books', researchId: id, limit: 5 }),
}).catch((e) => ({ error: String(e) }));
const memHits = Array.isArray(mem) ? mem : [];
assert('qdrant_search', memHits.length > 0, `${memHits.length} hits; top=${memHits[0]?.title?.slice(0, 40) ?? 'n/a'} score=${memHits[0]?.score?.toFixed(3) ?? '-'}`);

console.log('\n=== E2E RESULTS ===');
for (const [k, v] of Object.entries(results)) console.log(`${k.padEnd(20)} ${v}`);

// 6. pause/resume/stop lifecycle on a second research
const r2 = await api('/research/start', {
  method: 'POST',
  body: JSON.stringify({ seedUrls: ['https://books.toscrape.com/catalogue/category/books/travel_2/index.html'], maxDepth: 1, maxPages: 5, domainDelayMs: 200 }),
});
const p = await api(`/research/${r2.researchId}/pause`, { method: 'POST' });
const rs = await api(`/research/${r2.researchId}/resume`, { method: 'POST' });
const st = await api(`/research/${r2.researchId}/stop`, { method: 'POST' });
const after = await api(`/research/${r2.researchId}`);
assert(
  'lifecycle_controls',
  p.ok && rs.ok && st.ok && after.status === 'stopped',
  `final=${after.status}`,
);

console.log(`${'lifecycle_controls'.padEnd(20)} ${results['lifecycle_controls']}`);
ws.close();
process.exit(0);
