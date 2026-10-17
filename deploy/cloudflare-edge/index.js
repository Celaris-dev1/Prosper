// Edge for prosper.qzz.io: passes every request to the licensing server running on the instabox machine, and pings it every
// 15 minutes so the machine never pauses for idleness (it pauses after 30). If the machine is paused, a request wakes it and
// is retried a few times.
const wake = (env) => fetch(env.BOX_URL + '/health', { signal: AbortSignal.timeout(20000) }).then((r) => r.ok).catch(() => false);

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const body = ['GET', 'HEAD'].includes(req.method) ? undefined : await req.arrayBuffer();
    for (let i = 0; i < 4; i++) {
      try {
        const r = await fetch(env.BOX_URL + url.pathname + url.search, { method: req.method, headers: req.headers, body, redirect: 'manual' });
        // our own 503s (e.g. card unavailable) are JSON and must pass through; a paused box answers 502/503 with something else
        if (r.status !== 502 && !(r.status === 503 && !(r.headers.get('content-type') || '').includes('application/json'))) return r;
      } catch { /* box asleep or restarting */ }
      await wake(env);
      await new Promise((ok) => setTimeout(ok, 3000));
    }
    return new Response(JSON.stringify({ detail: 'Licence server is starting, try again in a minute.' }), { status: 503, headers: { 'content-type': 'application/json', 'retry-after': '30' } });
  },
  async scheduled(_e, env) { await wake(env); },
};
