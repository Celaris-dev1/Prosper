// MERGE CLI — single-binary TypeScript entrypoint (Bun).
// Spec §3.7: `merge chat|edit|agent|review|cost`
//
// Talks to the local merge-server over HTTP. No cloud calls from the CLI itself.

const DEFAULT_GATEWAY = process.env.MERGE_URL ?? "http://localhost:8080";

type Json = Record<string, unknown>;

async function call(path: string, init: RequestInit = {}): Promise<Json> {
  const url = `${DEFAULT_GATEWAY}${path}`;
  const r = await fetch(url, {
    ...init,
    headers: { "content-type": "application/json", ...(init.headers ?? {}) },
  });
  const text = await r.text();
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`bad response (${r.status}): ${text.slice(0, 200)}`);
  }
}

async function streamTask(taskId: string): Promise<void> {
  const r = await fetch(`${DEFAULT_GATEWAY}/api/v1/tasks/${taskId}/stream`);
  if (!r.body) throw new Error("no stream");
  const reader = r.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    for (;;) {
      const i = buf.indexOf("\n\n");
      if (i < 0) break;
      const frame = buf.slice(0, i);
      buf = buf.slice(i + 2);
      const line = frame.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;
      const ev = JSON.parse(line.slice(6));
      printEvent(ev);
    }
  }
}

function printEvent(ev: Record<string, unknown>): void {
  const type = String(ev.type ?? "");
  switch (type) {
    case "plan":
      console.log("\n── plan ──");
      console.log(pretty(ev.content));
      break;
    case "progress":
      if (typeof ev.step === "number") {
        console.log(`  [${ev.step}/${ev.total}] ${ev.content ?? ""}`);
      } else {
        console.log(`  … ${ev.content ?? ""}`);
      }
      break;
    case "tool_result":
      console.log(`  ✓ ${ev.tool}.${ev.action ?? ""} ${ev.path ?? ""} (${ev.status})`);
      break;
    case "gate_result":
      console.log(`\n  gate: ${ev.status}`);
      console.log(pretty(ev.content).split("\n").map((l) => "    " + l).join("\n"));
      break;
    case "complete":
      console.log(`\n✓ ${ev.status ?? "done"} — ${ev.summary ?? ""}`);
      break;
    case "error":
      console.error(`✗ ${ev.content ?? "error"}`);
      break;
    default:
      console.log(`  [${type}] ${ev.content ?? ""}`);
  }
}

function pretty(v: unknown): string {
  if (typeof v === "string") return v;
  return JSON.stringify(v, null, 2);
}

// ---- subcommands -----------------------------------------------------------

async function cmdChat(prompt: string): Promise<void> {
  const r = await call("/api/v1/chat", {
    method: "POST",
    body: JSON.stringify({ messages: [{ role: "user", content: prompt }] }),
  });
  console.log(`[${r.provider} · ${r.latency_ms}ms · ${r.used_model ?? r.model ?? ""}]`);
  console.log(r.content as string);
}

async function cmdAgent(prompt: string, opts: { workdir?: string; approve: boolean }): Promise<void> {
  const r = await call("/api/v1/tasks", {
    method: "POST",
    body: JSON.stringify({ prompt, work_dir: opts.workdir ?? ".", approve: opts.approve }),
  });
  const task = r.task as { id: string } | undefined;
  if (!task) {
    console.error("failed to create task:", r);
    process.exit(1);
  }
  console.log(`task ${task.id} — streaming…`);
  await streamTask(task.id);
  const final = await call(`/api/v1/tasks/${task.id}`);
  console.log("\nresult:", pretty(final));
}

async function cmdEdit(prompt: string, opts: { workdir?: string }): Promise<void> {
  await cmdAgent(`Edit: ${prompt}\nApply the minimum change to satisfy the request.`, { ...opts, approve: true });
}

async function cmdReview(opts: { workdir?: string }): Promise<void> {
  const r = await call("/api/v1/quality/run", {
    method: "POST",
    body: JSON.stringify({ work_dir: opts.workdir ?? "." }),
  });
  console.log(pretty(r));
}

async function cmdCost(): Promise<void> {
  const [spend, metrics] = await Promise.all([
    call("/api/v1/budget"),
    call("/api/v1/metrics"),
  ]);
  console.log("budget:", pretty(spend));
  console.log("\nrouting metrics:\n" + String(metrics));
}

async function cmdRoute(prompt: string): Promise<void> {
  const r = await call("/api/v1/router/route", {
    method: "POST",
    body: JSON.stringify({ prompt, context_tokens: 8000, budget_remaining_usd: 100 }),
  });
  console.log(pretty(r));
}

async function cmdHealth(): Promise<void> {
  const r = await call("/health");
  console.log(pretty(r));
}

function help(): void {
  console.log(`merge — sovereign coding platform CLI

Usage:
  merge chat <prompt>                    one-shot chat
  merge agent <prompt> [--cwd DIR]       run plan-then-execute agent
  merge edit <prompt> [--cwd DIR]        apply a small edit
  merge review [--cwd DIR]               run the quality gate on the workdir
  merge route <prompt>                   show cascade decision
  merge cost                             budget + escalation metrics
  merge health                           ping the gateway

Env:
  MERGE_URL  gateway base URL (default http://localhost:8080)
`);
}

// ---- arg parsing -----------------------------------------------------------

type Parsed = { cmd: string; args: string[]; flags: Record<string, string | boolean> };

function parseArgs(argv: string[]): Parsed {
  const [cmd, ...rest] = argv;
  const args: string[] = [];
  const flags: Record<string, string | boolean> = {};
  for (let i = 0; i < rest.length; i++) {
    const t = rest[i]!;
    if (t === "--cwd" || t === "--workdir") {
      flags.cwd = rest[++i] ?? ".";
    } else if (t === "--approve" || t === "-y") {
      flags.approve = true;
    } else if (t === "--help" || t === "-h") {
      flags.help = true;
    } else {
      args.push(t);
    }
  }
  return { cmd: cmd ?? "help", args, flags };
}

async function main(): Promise<void> {
  const { cmd, args, flags } = parseArgs(process.argv.slice(2));
  if (flags.help || cmd === "help" || cmd === "") {
    help();
    return;
  }
  const prompt = args.join(" ").trim();
  try {
    switch (cmd) {
      case "chat":    if (!prompt) return help(); await cmdChat(prompt); break;
      case "agent":   if (!prompt) return help(); await cmdAgent(prompt, { workdir: flags.cwd as string, approve: !!flags.approve }); break;
      case "edit":    if (!prompt) return help(); await cmdEdit(prompt, { workdir: flags.cwd as string }); break;
      case "review":  await cmdReview({ workdir: flags.cwd as string }); break;
      case "route":   if (!prompt) return help(); await cmdRoute(prompt); break;
      case "cost":    await cmdCost(); break;
      case "health":  await cmdHealth(); break;
      default:        help();
    }
  } catch (e) {
    console.error("error:", (e as Error).message);
    process.exit(1);
  }
}

main();
