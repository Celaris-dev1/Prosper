/**
 * Prosper UI — Production Server
 * Starts the Python backend + sidecar + agent, then serves the built
 * static frontend and proxies /prosper-api/* to the Python backend.
 */
import http from "http";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { spawn } from "child_process";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = parseInt(process.env.PORT || "3000", 10);
const BACKEND_PORT = 8000;
const STATIC_DIR = path.join(__dirname, "dist/public");

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript",
  ".mjs": "application/javascript",
  ".css": "text/css",
  ".json": "application/json",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
  ".txt": "text/plain",
};

// ── Start backend services ───────────────────────────────────────
console.log("[server.mjs] Launching backend services via start.sh …");
const backendProc = spawn("bash", ["/home/runner/workspace/prosper-backend/start.sh"], {
  stdio: "inherit",
  env: { ...process.env, PORT: String(BACKEND_PORT) },
});
backendProc.on("error", (e) => console.error("[server.mjs] backend error:", e.message));

// Give services a few seconds to initialise before accepting traffic
await new Promise((r) => setTimeout(r, 4000));
console.log("[server.mjs] Services ready — starting HTTP server on port", PORT);

// ── Proxy helper ─────────────────────────────────────────────────
function proxyToBackend(req, res) {
  // Strip /prosper-api prefix; backend handles bare paths like /chat, /health …
  const backendPath = req.url.replace(/^\/prosper-api/, "") || "/";
  const opts = {
    hostname: "localhost",
    port: BACKEND_PORT,
    path: backendPath,
    method: req.method,
    headers: { ...req.headers, host: `localhost:${BACKEND_PORT}` },
  };

  const proxyReq = http.request(opts, (proxyRes) => {
    res.writeHead(proxyRes.statusCode ?? 502, proxyRes.headers);
    proxyRes.pipe(res, { end: true });
  });

  proxyReq.on("error", (e) => {
    console.error("[server.mjs] proxy error:", e.message);
    if (!res.headersSent) {
      res.writeHead(502, { "Content-Type": "text/plain" });
    }
    res.end("Backend unavailable — " + e.message);
  });

  if (req.method !== "GET" && req.method !== "HEAD") {
    req.pipe(proxyReq, { end: true });
  } else {
    proxyReq.end();
  }
}

// ── Static file helper ───────────────────────────────────────────
function serveStatic(req, res) {
  const urlPath = req.url.split("?")[0];
  let filePath = path.join(STATIC_DIR, urlPath);

  try {
    const stat = fs.statSync(filePath);
    if (stat.isDirectory()) filePath = path.join(filePath, "index.html");
  } catch {
    // fall through to SPA catch-all
    filePath = path.join(STATIC_DIR, "index.html");
  }

  const ext = path.extname(filePath).toLowerCase();
  const contentType = MIME[ext] || "application/octet-stream";

  fs.readFile(filePath, (err, data) => {
    if (err) {
      // SPA fallback
      fs.readFile(path.join(STATIC_DIR, "index.html"), (e2, html) => {
        if (e2) { res.writeHead(404); res.end("Not found"); return; }
        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
        res.end(html);
      });
      return;
    }
    res.writeHead(200, { "Content-Type": contentType });
    res.end(data);
  });
}

// ── HTTP server ──────────────────────────────────────────────────
const server = http.createServer((req, res) => {
  if (req.url.startsWith("/prosper-api")) {
    proxyToBackend(req, res);
  } else {
    serveStatic(req, res);
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`[server.mjs] Prosper production server running on :${PORT}`);
});
