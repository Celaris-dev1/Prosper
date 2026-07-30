import { useState, useRef, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { useConnection } from "@/lib/useConnection";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { PlayCircle, RefreshCw, Clock } from "lucide-react";
import { toast } from "sonner";
import { motion, AnimatePresence } from "framer-motion";

const EXAMPLES = [
  "Research top SaaS trends → pick best idea → build MVP landing page → write 3 launch tweets",
  "Scrape competitor pricing from 3 sites and write a comparison blog post",
  "Build a REST API for a todo app with JWT auth, then write the README and 5 tweets",
  "Analyze top 10 Python web frameworks, recommend one for a startup, write a breakdown",
];

const TYPE_COLORS: Record<string, string> = {
  research: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  think:    "bg-purple-500/10 text-purple-400 border-purple-500/30",
  build:    "bg-yellow-500/10 text-yellow-400 border-yellow-500/30",
  write:    "bg-green-500/10 text-green-400 border-green-500/30",
  analyze:  "bg-red-500/10 text-red-400 border-red-500/30",
  remember: "bg-muted text-muted-foreground border-border",
};

function StepBadge({ type }: { type: string }) {
  const cls = TYPE_COLORS[type] || "bg-muted text-muted-foreground border-border";
  return <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wide border ${cls}`}>{type}</span>;
}

interface Step { step: number; type: string; title: string; }
interface LogLine { kind: "decomposed" | "step_start" | "step_done" | "step_error" | "done" | "error" | "info"; step?: number; type?: string; title?: string; output?: string; error?: string; step_count?: number; steps?: Step[]; }

interface Job { run_id: string; goal: string; status: string; step_count: number; started_at?: number; }

export function RunPage() {
  const { baseUrl, secret } = useConnection();
  const [goal, setGoal] = useState("");
  const [running, setRunning] = useState(false);
  const [log, setLog] = useState<LogLine[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [statusPill, setStatusPill] = useState<string>("");
  const [history, setHistory] = useState<Job[]>([]);
  const outputRef = useRef<HTMLDivElement>(null);

  const scrollDown = () => { if (outputRef.current) outputRef.current.scrollTop = outputRef.current.scrollHeight; };
  useEffect(() => { scrollDown(); }, [log]);

  const loadHistory = async () => {
    try { const d = await prosperFetch("/run/jobs"); setHistory(d.jobs || []); } catch {}
  };
  useEffect(() => { loadHistory(); }, []);

  const runGoal = async () => {
    if (!goal.trim() || running) return;
    setRunning(true);
    setLog([]);
    setStatusPill("running");
    setRunId(null);
    try {
      const job = await prosperFetch("/run", { method: "POST", body: JSON.stringify({ goal }) });
      const id = job.run_id;
      setRunId(id);
      setLog(l => [...l, { kind: "info", title: `run_id: ${id}` }]);

      const url = `${baseUrl.replace(/\/$/, "")}/run/${id}/stream`;
      const es = new EventSource(url);
      await new Promise<void>((resolve) => {
        es.onmessage = (e) => {
          if (e.data === "[DONE]") { es.close(); resolve(); return; }
          try {
            const ev = JSON.parse(e.data);
            setLog(l => [...l, ev as LogLine]);
            if (ev.event === "done" || ev.event === "error") { es.close(); resolve(); }
          } catch {}
        };
        es.onerror = () => { es.close(); resolve(); };
        setTimeout(() => { es.close(); resolve(); }, 600000);
      });
      setStatusPill("done");
      loadHistory();
    } catch (e: any) {
      setLog(l => [...l, { kind: "error", error: e.message }]);
      setStatusPill("failed");
    }
    setRunning(false);
  };

  const viewJob = async (id: string) => {
    try {
      const job = await prosperFetch(`/run/${id}`);
      setLog([{ kind: "info", title: `Viewing run: ${id}` }]);
      (job.steps || []).forEach((s: Step) => {
        setLog(l => [...l, { kind: "step_start", step: s.step, type: s.type, title: s.title }]);
        const out = job.results?.[String(s.step)];
        if (out) setLog(l => [...l, { kind: "step_done", step: s.step, output: out }]);
      });
      if (job.error) setLog(l => [...l, { kind: "error", error: job.error }]);
      setStatusPill(job.status);
    } catch (e: any) { toast.error(e.message); }
  };

  const pillColor: Record<string, string> = { running: "bg-yellow-500/15 text-yellow-400", done: "bg-green-500/15 text-green-400", failed: "bg-red-500/15 text-red-400", queued: "bg-muted text-muted-foreground" };
  const dotColor: Record<string, string> = { done: "bg-green-500", running: "bg-yellow-500", failed: "bg-red-500", queued: "bg-muted-foreground" };

  return (
    <div className="flex h-full w-full gap-4">
      {/* Left */}
      <div className="w-72 flex-shrink-0 flex flex-col gap-3">
        <Card>
          <CardContent className="p-4 flex flex-col gap-3">
            <div className="flex items-center gap-2">
              <PlayCircle className="h-4 w-4 text-primary" />
              <span className="font-semibold text-sm">Goal Runner</span>
              <Badge variant="outline" className="text-[9px] ml-auto">✦ 3.13</Badge>
            </div>
            <Textarea
              value={goal}
              onChange={e => setGoal(e.target.value)}
              placeholder="Research top SaaS trends, pick the best idea, build an MVP…"
              className="min-h-[90px] text-sm resize-none"
            />
            <Button onClick={runGoal} disabled={running || !goal.trim()} className="w-full gap-2">
              <PlayCircle className="h-4 w-4" />
              {running ? "Running…" : "Run Goal"}
            </Button>
            <div>
              <div className="text-[10px] uppercase font-bold text-muted-foreground tracking-wider mb-2">Examples</div>
              <div className="flex flex-col gap-1.5">
                {EXAMPLES.map((ex, i) => (
                  <button key={i} onClick={() => setGoal(ex)} className="text-left text-[11px] text-muted-foreground hover:text-foreground border border-border rounded-md px-2.5 py-1.5 bg-muted/30 hover:bg-muted transition-colors leading-snug w-full">
                    {ex}
                  </button>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="flex-1 overflow-hidden flex flex-col">
          <div className="flex items-center justify-between px-4 py-3 border-b">
            <span className="text-[10px] uppercase font-bold tracking-wider text-muted-foreground">History</span>
            <Button variant="ghost" size="icon" className="h-6 w-6" onClick={loadHistory}><RefreshCw className="h-3 w-3" /></Button>
          </div>
          <ScrollArea className="flex-1 p-3">
            <div className="flex flex-col gap-2">
              {history.length === 0 && <div className="text-xs text-muted-foreground text-center py-4">No runs yet</div>}
              {history.map(j => (
                <button key={j.run_id} onClick={() => viewJob(j.run_id)} className="text-left border border-border rounded-lg p-2.5 hover:bg-muted transition-colors w-full">
                  <div className="flex items-center gap-1.5 mb-1">
                    <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dotColor[j.status] || "bg-muted-foreground"}`} />
                    <span className="text-[10px] font-bold uppercase text-muted-foreground">{j.status}</span>
                    {j.started_at && <span className="ml-auto text-[10px] text-muted-foreground flex items-center gap-1"><Clock className="h-2.5 w-2.5" />{new Date(j.started_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>}
                  </div>
                  <div className="text-[11px] text-foreground truncate">{j.goal}</div>
                  <div className="text-[10px] text-muted-foreground mt-0.5">{j.step_count} steps · {j.run_id.slice(0, 8)}</div>
                </button>
              ))}
            </div>
          </ScrollArea>
        </Card>
      </div>

      {/* Terminal */}
      <div className="flex-1 flex flex-col border border-border rounded-xl overflow-hidden bg-[#050505] min-w-0">
        <div className="flex items-center gap-2 px-4 py-2.5 bg-card border-b border-border flex-shrink-0">
          <span className="w-3 h-3 rounded-full bg-[#ff5f57]" />
          <span className="w-3 h-3 rounded-full bg-[#febc2e]" />
          <span className="w-3 h-3 rounded-full bg-[#28c840]" />
          <span className="flex-1 text-[11px] font-mono text-muted-foreground ml-2">{runId ? `prosper run — ${runId}` : "prosper run — idle"}</span>
          {statusPill && <span className={`text-[10px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full ${pillColor[statusPill] || ""}`}>{statusPill}</span>}
        </div>
        <div ref={outputRef} className="flex-1 overflow-y-auto p-4 font-mono text-xs leading-relaxed flex flex-col gap-2">
          {log.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center gap-3 text-muted-foreground">
              <div className="text-4xl opacity-10">◈</div>
              <div className="text-sm">Enter a goal and click <strong>Run Goal</strong></div>
              <div className="text-xs opacity-60">Prosper decomposes it into steps and executes them live</div>
            </div>
          )}
          <AnimatePresence>
            {log.map((line, i) => (
              <motion.div key={i} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }}>
                {line.kind === "info" && <div className="text-muted-foreground text-[11px]">▸ {line.title}</div>}
                {line.kind === "decomposed" && (
                  <div className="border border-green-500/20 bg-green-500/5 rounded-lg p-3">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-green-400 mb-2">Pipeline — {line.steps?.length} steps</div>
                    {line.steps?.map(s => (
                      <div key={s.step} className="flex items-center gap-2 py-0.5 text-[11px] text-muted-foreground">
                        <span className="text-muted-foreground/50 w-4">{s.step}.</span>
                        <StepBadge type={s.type} />
                        <span>{s.title}</span>
                      </div>
                    ))}
                  </div>
                )}
                {line.kind === "step_start" && (
                  <div className="border border-primary/20 bg-primary/5 rounded-lg p-3 flex items-center gap-2">
                    <span className="text-muted-foreground/50 text-[10px]">Step {line.step}</span>
                    <StepBadge type={line.type || ""} />
                    <span className="text-[12px] font-medium text-foreground/80">{line.title}</span>
                    {running && <span className="ml-auto w-3 h-3 rounded-full border-2 border-primary/30 border-t-primary animate-spin" />}
                  </div>
                )}
                {line.kind === "step_done" && (
                  <div className="pl-4 border-l border-green-500/30 text-[11px] text-muted-foreground whitespace-pre-wrap max-h-28 overflow-y-auto">
                    ✅ {(line.output || "").slice(0, 500)}{(line.output || "").length > 500 ? "…" : ""}
                  </div>
                )}
                {(line.kind === "step_error" || line.kind === "error") && (
                  <div className="text-red-400 text-[11px]">❌ {line.error}</div>
                )}
                {line.kind === "done" && (
                  <div className="border border-green-500/30 bg-green-500/8 rounded-lg p-3">
                    <div className="text-green-400 font-bold text-sm">✅ Goal complete — {line.step_count} step{line.step_count !== 1 ? "s" : ""}</div>
                  </div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
