#!/usr/bin/env node
import { spawn } from 'node:child_process';

const proc = spawn('node', ['dist/mcp/server.js'], { stdio: ['pipe', 'pipe', 'pipe'] });

let buf = '';
const pending = new Map();
let nextId = 1;

proc.stdout.on('data', (d) => {
  buf += d.toString();
  let idx;
  while ((idx = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (!line) continue;
    try {
      const msg = JSON.parse(line);
      if (msg.id !== undefined && pending.has(msg.id)) {
        pending.get(msg.id)(msg);
        pending.delete(msg.id);
      }
    } catch { /* skip */ }
  }
});
proc.stderr.on('data', (d) => process.stderr.write('[mcp-log] ' + d.toString()));

function rpc(method, params) {
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, resolve);
    proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n');
    setTimeout(() => reject(new Error('timeout: ' + method)), 15000);
  });
}

const results = {};
try {
  await rpc('initialize', {
    protocolVersion: '2025-06-18',
    capabilities: {},
    clientInfo: { name: 'smoke-test', version: '0.0.1' },
  }).then((m) => {
    results.initialize = m.result?.serverInfo?.name === 'discovery' ? 'PASS' : 'FAIL:' + JSON.stringify(m.result);
  });

  await rpc('notifications/initialized', {});
  const tools = await rpc('tools/list', {}).then((m) => m.result?.tools ?? []);
  results.tools_list = tools.map((t) => t.name);

  // start a tiny research directly through MCP
  const start = await rpc('tools/call', {
    name: 'start_research',
    arguments: {
      seedUrls: ['https://example.com'],
      maxDepth: 1,
      maxPages: 3,
      domainDelayMs: 100,
      requestTimeoutMs: 10000,
    },
  });
  const payload = JSON.parse(start.result.content[0].text);
  results.start_research = payload.ok ? 'PASS researchId=' + payload.data.researchId : 'FAIL';

  if (payload.data?.researchId) {
    const status = await rpc('tools/call', {
      name: 'get_research',
      arguments: { researchId: payload.data.researchId },
    });
    const st = JSON.parse(status.result.content[0].text);
    results.get_research = st.ok && st.data.stats ? 'PASS visited=' + st.data.stats.visited : 'FAIL';
  }

  console.log('\n=== MCP SMOKE TEST ===');
  console.log(JSON.stringify(results, null, 2));
} catch (e) {
  console.error('SMOKE ERROR:', e.message);
}
proc.kill('SIGTERM');
process.exit(0);
