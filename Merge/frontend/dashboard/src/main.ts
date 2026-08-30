// MERGE dashboard SPA — talks to /api/v1/* and /api/v1/tasks/{id}/stream.

const $ = <T extends HTMLElement = HTMLElement>(id: string): T => {
  const el = document.getElementById(id);
  if (!el) throw new Error("missing #" + id);
  return el as T;
};

async function j<T = unknown>(url: string, opts: RequestInit = {}): Promise<T> {
  const r = await fetch(url, {
    headers: { "content-type": "application/json" },
    ...opts,
  });
  return r.json() as Promise<T>;
}

function esc(s: unknown): string {
  return String(s ?? "").replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]!));
}

function addEv(type: string, text: string): void {
  const d = document.createElement("div");
  d.className = "ev " + (type === "complete" ? "done" : type === "error" ? "err" : type === "gate_result" ? "gate" : "");
  d.innerHTML = "<b>" + esc(type) + "</b> " + esc(text).slice(0, 400);
  $("events").prepend(d);
}

type Task = { id: string; status?: string; summary?: string; output_action?: string; risk_score?: number; gate_summary?: string };

async function runTask(): Promise<void> {
  $("events").innerHTML = "";
  $("gateReport").textContent = "";
  const body: Record<string, unknown> = {
    prompt: $("prompt").value,
    approve: ($("approve") as HTMLInputElement).checked,
  };
  const wd = $("workdir").value.trim();
  if (wd) body.work_dir = wd;
  const j1 = await j<{ task?: Task; needs_approval?: boolean; stream?: string }>("/api/v1/tasks", {
    method: "POST",
    body: JSON.stringify(body),
  });
  if (j1.needs_approval) {
    addEv("plan", "plan received — approving automatically…");
    const j2 = await j<Task>(`/api/v1/tasks/${j1.task!.id}/approve`, { method: "POST" });
    renderTask(j2);
  } else if (j1.task) {
    renderTask(j1.task);
  } else {
    addEv("error", JSON.stringify(j1));
  }
}

function renderTask(t: Task): void {
  if (!t) return;
  addEv("complete", `${t.summary ?? t.status ?? "done"} — ${t.output_action ?? ""} (risk ${(t.risk_score ?? 0).toFixed(2)})`);
  if (t.gate_summary) $("gateReport").textContent = t.gate_summary;
}

async function doChat(): Promise<void> {
  const q = $("chatIn").value;
  if (!q) return;
  $("chatOut").textContent = "thinking…";
  const r = await j<{ content?: string; error?: string; provider?: string; latency_ms?: number }>("/api/v1/chat", {
    method: "POST",
    body: JSON.stringify({ messages: [{ role: "user", content: q }] }),
  });
  $("chatOut").textContent = r.content ? `[${r.provider} · ${r.latency_ms}ms]\n${r.content}` : `error: ${r.error}`;
}

async function doRoute(): Promise<void> {
  const p = $("routePrompt").value;
  if (!p) return;
  const r = await j("/api/v1/router/route", {
    method: "POST",
    body: JSON.stringify({ prompt: p, task_type: "", context_tokens: 8000, budget_remaining_usd: 100 }),
  });
  $("routeOut").textContent = JSON.stringify(r, null, 2);
}

type Stats = { chunks?: number; files?: number; duration_ms?: number };
type Provider = { name: string };

async function loadStats(): Promise<void> {
  const st = await j<Stats>("/api/v1/context/status");
  $("stats").innerHTML =
    `<div><div class="v">${st.chunks ?? 0}</div><div class="k">chunks</div></div>` +
    `<div><div class="v">${st.files ?? 0}</div><div class="k">files</div></div>` +
    `<div><div class="v">${st.duration_ms ?? 0}ms</div><div class="k">index time</div></div>`;
  const p = await j<Provider[]>("/api/v1/providers");
  $("providers").textContent = "providers: " + (p ?? []).map((x) => x.name).join(" → ");
}

$("run").addEventListener("click", () => void runTask());
$("chatBtn").addEventListener("click", () => void doChat());
$("routeBtn").addEventListener("click", () => void doRoute());
void loadStats();
