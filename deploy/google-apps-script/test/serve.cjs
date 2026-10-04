// Serves the .gs files' doGet/doPost the way the Apps Script web app does (POST /exec -> 302 -> GET /echo/<id>, always HTTP 200), for the Python client tests.
const http = require('http'), { makeEnv } = require('./gas_mock.cjs');
const g = makeEnv(); g.props.BANK_REQUIRE_DKIM = '0';
const echoes = {}; let n = 0;
http.createServer((req, res) => {
  const url = new URL(req.url, 'http://x');
  if (url.pathname.startsWith('/echo/')) { res.writeHead(200, { 'content-type': 'application/json' }); res.end(echoes[url.pathname.slice(6)] || '{}'); return; }
  if (url.pathname === '/pubkey') { res.end(g.publicKey); return; }
  if (url.pathname === '/threads') { res.end('ok'); return; }
  let body = ''; req.on('data', (c) => (body += c)); req.on('end', () => {
    const e = { parameter: Object.fromEntries(url.searchParams), postData: { contents: body } };
    const out = req.method === 'POST' ? g.ctx.doPost(e) : g.ctx.doGet(e);
    const id = String(++n); echoes[id] = out.text || out.html || '';
    res.writeHead(302, { location: `/echo/${id}` }); res.end();
  });
}).listen(0, '127.0.0.1', function () { console.log(this.address().port); });
