// MERGE VS Code extension — TypeScript entrypoint.
// Spec §3.7: ghost-text autocomplete hot path bypasses the gateway; control
// plane (chat, agent, status bar) hits the gateway.
//
// v0.1: this file ships the control-plane side. Autocomplete registers an
// InlineCompletionItemProvider that calls the local vLLM/Ollama OpenAI-
// compatible /v1/completions endpoint directly (hot path).

import * as vscode from "vscode";

const CFG = () => vscode.workspace.getConfiguration("merge");
const gateway = (): string => CFG().get<string>("gatewayUrl") ?? "http://localhost:8080";

async function call<T = unknown>(path: string, init: RequestInit = {}): Promise<T> {
  const r = await fetch(`${gateway()}${path}`, {
    ...init,
    headers: { "content-type": "application/json", ...(init.headers ?? {}) },
  });
  return r.json() as Promise<T>;
}

async function streamTaskEvents(taskId: string, panel: vscode.WebviewPanel): Promise<void> {
  const r = await fetch(`${gateway()}/api/v1/tasks/${taskId}/stream`);
  if (!r.body) return;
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
      panel.webview.postMessage({ kind: "event", event: ev });
    }
  }
}

function chatPanel(): vscode.WebviewPanel {
  const panel = vscode.window.createWebviewPanel(
    "merge.chat",
    "MERGE chat",
    vscode.ViewColumn.Beside,
    { enableScripts: true }
  );
  panel.webview.html = `<!doctype html><html><body style="font-family:ui-monospace,Menlo,monospace;padding:12px;color:#e8e6e3;background:#0a0a0c">
    <h3>MERGE chat</h3>
    <div id="log" style="white-space:pre-wrap;font-size:12px"></div>
    <input id="q" style="width:100%;padding:6px;margin-top:8px;background:#0c0c0f;color:#e8e6e3;border:1px solid #232329" placeholder="ask MERGE…" />
    <script>
      const vs = acquireVsCodeApi();
      const log = document.getElementById('log');
      const q = document.getElementById('q');
      q.addEventListener('keydown', e => { if (e.key === 'Enter') { vs.postMessage({ kind:'ask', text: q.value }); q.value=''; } });
      window.addEventListener('message', e => {
        const m = e.data;
        if (m.kind === 'token' || m.kind === 'reply') { log.textContent += (m.text || '') + (m.kind==='token' ? '' : '\\n\\n'); }
      });
    </script>
  </body></html>`;
  panel.webview.onDidReceiveMessage(async (m: { kind: string; text?: string }) => {
    if (m.kind === "ask" && m.text) {
      const r = await call<{ content?: string; error?: string }>("/api/v1/chat", {
        method: "POST",
        body: JSON.stringify({ messages: [{ role: "user", content: m.text }] }),
      });
      panel.webview.postMessage({ kind: "reply", text: r.content ?? r.error ?? "(no response)" });
    }
  });
  return panel;
}

async function cmdAgent(): Promise<void> {
  const prompt = await vscode.window.showInputBox({ prompt: "MERGE agent task" });
  if (!prompt) return;
  const panel = vscode.window.createWebviewPanel("merge.agent", "MERGE agent", vscode.ViewColumn.Beside, { enableScripts: true });
  panel.webview.html = `<!doctype html><html><body style="font-family:ui-monospace,Menlo,monospace;padding:12px;background:#0a0a0c;color:#e8e6e3;font-size:12px"><pre id="log"></pre><script>const log=document.getElementById('log');window.addEventListener('message',e=>{const m=e.data;if(m.kind==='event'){log.textContent += '['+m.event.type+'] '+(m.event.content||m.event.summary||'')+'\\n';}});</script></body></html>`;
  const r = await call<{ task?: { id: string }; error?: string }>("/api/v1/tasks", {
    method: "POST",
    body: JSON.stringify({ prompt, approve: true, work_dir: vscode.workspace.workspaceFolders?.[0]?.uri.fsPath ?? "." }),
  });
  if (r.error || !r.task) {
    void vscode.window.showErrorMessage("MERGE: " + (r.error ?? "task failed"));
    return;
  }
  await streamTaskEvents(r.task.id, panel);
}

async function cmdRoute(): Promise<void> {
  const prompt = await vscode.window.showInputBox({ prompt: "Prompt to classify" });
  if (!prompt) return;
  const r = await call("/api/v1/router/route", {
    method: "POST",
    body: JSON.stringify({ prompt, context_tokens: 8000, budget_remaining_usd: 100 }),
  });
  void vscode.window.showInformationMessage("MERGE: " + JSON.stringify(r));
}

async function cmdCost(): Promise<void> {
  const [spend, metrics] = await Promise.all([
    call("/api/v1/budget"),
    call("/api/v1/metrics"),
  ]);
  const doc = await vscode.workspace.openTextDocument({ content: "budget:\n" + JSON.stringify(spend, null, 2) + "\n\nmetrics:\n" + String(metrics), language: "json" });
  void vscode.window.showTextDocument(doc);
}

class MergeInlineCompletionProvider implements vscode.InlineCompletionItemProvider {
  async provideInlineCompletionItems(
    doc: vscode.TextDocument,
    pos: vscode.Position
  ): Promise<vscode.InlineCompletionItem[]> {
    // Spec §5.1: hot path bypasses the gateway. Read local vLLM/Ollama base URL
    // from the extension config; fall back to Ollama default.
    const localBase = CFG().get<string>("localBaseUrl") ?? "http://localhost:11434/v1";
    const model = CFG().get<string>("autocompleteModel") ?? "qwen2.5-coder:7b";

    const linePrefix = doc.lineAt(pos.line).text.substring(0, pos.character);
    const before = doc.getText(new vscode.Range(new vscode.Position(Math.max(0, pos.line - 50), 0), pos));
    const prompt = `\`\`\`${doc.languageId}\n${before}\n\`\`\``;
    const suffix = doc.getText(new vscode.Range(pos, new vscode.Position(pos.line + 50, 0)));
    const fill = "<FILL_HERE>";
    const fimPrompt = `${prompt}${fill}${suffix}`;

    try {
      const r = await fetch(`${localBase}/completions`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ model, prompt: fimPrompt, max_tokens: 64, temperature: 0.0, stop: ["\n\n", "```"] }),
      });
      if (!r.ok) return [];
      const j = (await r.json()) as { choices?: { text?: string }[] };
      const text = j.choices?.[0]?.text ?? "";
      if (!text) return [];
      return [
        new vscode.InlineCompletionItem(text, new vscode.Range(pos, pos)),
      ];
    } catch {
      return [];
    }
  }
}

export function activate(ctx: vscode.ExtensionContext): void {
  ctx.subscriptions.push(
    vscode.commands.registerCommand("merge.chat", () => chatPanel()),
    vscode.commands.registerCommand("merge.agent", () => void cmdAgent()),
    vscode.commands.registerCommand("merge.route", () => void cmdRoute()),
    vscode.commands.registerCommand("merge.cost", () => void cmdCost()),
    vscode.commands.registerCommand("merge.inlineEdit", async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return;
      const sel = editor.selection;
      await editor.edit((b) => b.replace(sel, "/* MERGE inline edit not yet implemented */"));
    }),
    vscode.languages.registerInlineCompletionItemProvider(
      { pattern: "**" },
      new MergeInlineCompletionProvider()
    )
  );

  // Status bar: model + spend (spec §3.7).
  const sb = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
  sb.text = "$(merge) MERGE: connecting…";
  sb.show();
  ctx.subscriptions.push(sb);
  call<{ spend?: number; cap?: number }>("/api/v1/budget")
    .then((b) => { sb.text = `$(merge) MERGE — $${(b.spend ?? 0).toFixed(2)} / $${b.cap ?? "∞"}`; })
    .catch(() => { sb.text = "$(merge) MERGE — offline"; });
}

export function deactivate(): void {}
