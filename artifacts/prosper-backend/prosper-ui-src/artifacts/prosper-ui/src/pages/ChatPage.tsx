import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowUp, History, Trash2, Wrench, Sparkles } from "lucide-react";
import { prosperRequest } from "@/lib/prosper";
import { LogoMark } from "@/components/Logo";
import { Button } from "@/components/ui/button";

interface Msg {
  id: string;
  role: "user" | "assistant";
  content: string;
  tool_name?: string;
  tool_result?: string;
}
interface Tool { name: string; description: string; server?: string }

const IDEAS = [
  "A tiny roguelike where every floor rewrites one rule",
  "A cozy farming game with a day and night cycle",
  "A neon twin-stick shooter with one-button dodge",
  "A 3D racing game on a floating island track",
];

export default function ChatPage() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [tools, setTools] = useState<Tool[]>([]);
  const end = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    prosperRequest("/chat/tools").then(async (r) => r.ok && setTools((await r.json()).tools || [])).catch(() => {});
    box.current?.focus();
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [msgs, busy]);

  const slash = input.startsWith("/") ? input.slice(1).split(" ")[0] : null;
  const suggestions = useMemo(
    () => (slash === null || input.includes(" ") ? [] : tools.filter((t) => t.name.toLowerCase().includes(slash.toLowerCase())).slice(0, 6)),
    [slash, input, tools],
  );

  const loadHistory = async () => {
    const r = await prosperRequest("/api/chat/history?limit=50").catch(() => null);
    if (r?.ok) setMsgs(((await r.json()).history || []).map((m: any, i: number) => ({ id: m.id || String(i), role: m.role, content: m.content, tool_name: m.tool_name, tool_result: m.response })));
  };

  const send = async (text = input) => {
    const message = text.trim();
    if (!message || busy) return;
    setMsgs((m) => [...m, { id: `u${Date.now()}`, role: "user", content: message }]);
    setInput("");
    setBusy(true);
    try {
      const r = await prosperRequest("/chat/send", { method: "POST", body: JSON.stringify({ message, mode: "auto", use_mcp: true }) });
      const d = await r.json().catch(() => ({}));
      setMsgs((m) => [...m, { id: `a${Date.now()}`, role: "assistant", content: r.ok ? d.response : `Something went wrong: ${d.detail || d.error || r.status}`, tool_name: d.tool_name, tool_result: d.tool_result }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { id: `a${Date.now()}`, role: "assistant", content: `Could not reach Prosper: ${e?.message || "network error"}` }]);
    } finally {
      setBusy(false);
      box.current?.focus();
    }
  };

  const onKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Tab" && suggestions.length) { e.preventDefault(); setInput(`/${suggestions[0].name} `); }
    else if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
  };

  return (
    <div className="mx-auto flex h-[calc(100vh-7.5rem)] min-h-[420px] w-full max-w-3xl flex-col">
      <div className="flex-1 overflow-y-auto pr-1">
        {msgs.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center gap-6 text-center">
            <LogoMark size={56} />
            <div>
              <h1 className="text-2xl font-semibold tracking-tight">What do you want to build?</h1>
              <p className="mt-1.5 text-sm text-muted-foreground">Describe a game in plain words. For a full build with live progress, open Conductor.</p>
            </div>
            <div className="grid w-full max-w-xl gap-2 sm:grid-cols-2">
              {IDEAS.map((idea) => (
                <button key={idea} onClick={() => send(idea)} className="flex items-start gap-2 rounded-xl border border-border bg-card px-3.5 py-3 text-left text-sm text-card-foreground transition-colors hover:border-primary/50 hover:bg-primary/5">
                  <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
                  {idea}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="flex flex-col gap-4 py-2">
            {msgs.map((m) => (
              <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${m.role === "user" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-card-foreground"}`}>
                  {m.tool_name && (
                    <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground"><Wrench className="h-3 w-3" aria-hidden />{m.tool_name}</div>
                  )}
                  <div className="whitespace-pre-wrap break-words">{m.content}</div>
                  {m.tool_result && m.tool_result !== m.content && (
                    <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-muted p-2.5 font-mono text-xs text-muted-foreground">{m.tool_result.slice(0, 1200)}</pre>
                  )}
                </div>
              </div>
            ))}
            {busy && (
              <div className="flex justify-start">
                <div className="flex gap-1 rounded-2xl border border-border bg-card px-4 py-3" aria-label="Prosper is thinking">
                  {[0, 150, 300].map((d) => <span key={d} className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground" style={{ animationDelay: `${d}ms` }} />)}
                </div>
              </div>
            )}
            <div ref={end} />
          </div>
        )}
      </div>

      <div className="relative pt-3">
        {suggestions.length > 0 && (
          <div className="absolute bottom-full left-0 right-0 mb-2 overflow-hidden rounded-xl border border-border bg-popover shadow-lg">
            {suggestions.map((t) => (
              <button key={t.name} onClick={() => { setInput(`/${t.name} `); box.current?.focus(); }} className="flex w-full items-baseline gap-3 px-3.5 py-2 text-left text-sm hover:bg-muted">
                <span className="font-mono text-xs text-primary">/{t.name}</span>
                <span className="truncate text-xs text-muted-foreground">{t.description}</span>
              </button>
            ))}
          </div>
        )}
        <div className="flex items-end gap-2 rounded-2xl border border-border bg-card p-2 transition-colors focus-within:border-primary/60">
          <textarea
            ref={box}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKey}
            rows={1}
            placeholder="Describe a game, or type / for tools"
            className="max-h-40 min-h-[40px] flex-1 resize-none bg-transparent px-2.5 py-2 text-sm outline-none placeholder:text-muted-foreground"
          />
          <Button size="icon" onClick={() => send()} disabled={busy || !input.trim()} aria-label="Send" className="h-9 w-9 shrink-0 rounded-xl">
            <ArrowUp className="h-4 w-4" />
          </Button>
        </div>
        <div className="mt-2 flex items-center justify-between px-1 text-[11px] text-muted-foreground">
          <span>{tools.length ? `${tools.length} tools connected` : "Enter to send, Shift+Enter for a new line"}</span>
          <span className="flex gap-3">
            <button onClick={loadHistory} className="flex items-center gap-1 hover:text-foreground"><History className="h-3 w-3" />History</button>
            <button onClick={() => setMsgs([])} className="flex items-center gap-1 hover:text-foreground"><Trash2 className="h-3 w-3" />Clear</button>
          </span>
        </div>
      </div>
    </div>
  );
}
