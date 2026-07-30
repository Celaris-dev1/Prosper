import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { useConnection } from "@/lib/useConnection";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Activity, RefreshCw, Radio } from "lucide-react";
import { toast } from "sonner";

interface Trace { trace_id: string; task: string; status: string; duration_ms?: number; started_at?: string; span_count?: number; }
interface EventLine { kind: string; data: any; ts: string; }

export function TelemetryPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Activity className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Telemetry</h2>
        <span className="text-sm text-muted-foreground ml-1">— Execution traces, event stream, and system stats</span>
      </div>
      <Tabs defaultValue="traces" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="traces">Traces</TabsTrigger><TabsTrigger value="events">Event Stream</TabsTrigger><TabsTrigger value="stats">Stats</TabsTrigger></TabsList>
        <TabsContent value="traces" className="flex-1 mt-0 min-h-0"><TracesTab /></TabsContent>
        <TabsContent value="events" className="flex-1 mt-0 min-h-0"><EventsTab /></TabsContent>
        <TabsContent value="stats" className="flex-1 mt-0 min-h-0"><StatsTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function TracesTab() {
  const [traces, setTraces] = useState<Trace[]>([]); const [selected, setSelected] = useState<any>(null); const [limit, setLimit] = useState(50);
  const load = async () => { try { const d = await prosperFetch(`/telemetry/traces?limit=${limit}`, { method: "GET" }); setTraces(d.traces || d || []); } catch {} };
  const loadTrace = async (id: string) => { try { const d = await prosperFetch(`/telemetry/traces/${id}`, { method: "GET" }); setSelected(d); } catch {} };
  useEffect(() => { load(); }, []);
  const statusColor: Record<string, string> = { done: "bg-green-500", running: "bg-yellow-500", failed: "bg-red-500" };
  return <div className="flex gap-4 h-full">
    <div className="w-72 flex-shrink-0 flex flex-col gap-3">
      <div className="flex gap-2"><Button variant="outline" size="sm" onClick={load} className="gap-1.5"><RefreshCw className="h-3.5 w-3.5" />Refresh</Button></div>
      <ScrollArea className="flex-1 border rounded-xl bg-card">
        <div className="p-3 flex flex-col gap-2">
          {traces.length === 0 && <div className="text-xs text-muted-foreground text-center py-4">No traces yet</div>}
          {traces.map(t => <button key={t.trace_id} onClick={() => loadTrace(t.trace_id)} className={`text-left border rounded-lg p-2.5 transition-colors w-full text-xs ${selected?.trace_id === t.trace_id ? "border-primary bg-primary/5" : "border-border hover:bg-muted"}`}>
            <div className="flex items-center gap-1.5 mb-1">
              <span className={`w-2 h-2 rounded-full flex-shrink-0 ${statusColor[t.status] || "bg-muted-foreground"}`} />
              <span className="font-mono text-[10px] text-muted-foreground">{t.trace_id.slice(0, 12)}</span>
              {t.duration_ms && <span className="ml-auto text-muted-foreground">{t.duration_ms}ms</span>}
            </div>
            <div className="font-medium truncate">{t.task}</div>
          </button>)}
        </div>
      </ScrollArea>
    </div>
    <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
      <div className="border-b p-3 bg-muted/50 font-medium text-sm">Trace Detail</div>
      <ScrollArea className="flex-1 p-4">
        {!selected ? <div className="text-muted-foreground text-center py-16 text-sm">Select a trace to view</div> :
          <div className="flex flex-col gap-3">
            <div className="flex gap-2 flex-wrap">
              <Badge variant="outline">{selected.status}</Badge>
              {selected.span_count && <Badge variant="outline">{selected.span_count} spans</Badge>}
              {selected.duration_ms && <Badge variant="outline">{selected.duration_ms}ms</Badge>}
            </div>
            {(selected.spans || []).map((s: any, i: number) => <Card key={i}><CardContent className="p-3 text-xs flex flex-col gap-1">
              <div className="flex items-center gap-2"><span className="font-medium">{s.name || s.operation}</span><Badge variant="secondary" className="text-[9px]">{s.status}</Badge><span className="ml-auto text-muted-foreground">{s.duration_ms}ms</span></div>
              {s.error && <div className="text-red-400">{s.error}</div>}
            </CardContent></Card>)}
            {!selected.spans?.length && <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(selected, null, 2)}</pre>}
          </div>}
      </ScrollArea>
    </div>
  </div>;
}

function EventsTab() {
  const { baseUrl, secret } = useConnection();
  const [events, setEvents] = useState<EventLine[]>([]); const [streaming, setStreaming] = useState(false); const [esRef, setEsRef] = useState<EventSource | null>(null);
  const start = () => {
    if (streaming) { esRef?.close(); setStreaming(false); return; }
    const es = new EventSource(`${baseUrl.replace(/\/$/, "")}/telemetry/events`);
    es.onmessage = e => { try { const d = JSON.parse(e.data); setEvents(prev => [{ kind: d.kind || "event", data: d, ts: new Date().toLocaleTimeString() }, ...prev].slice(0, 200)); } catch {} };
    es.onerror = () => { es.close(); setStreaming(false); };
    setEsRef(es); setStreaming(true);
  };
  useEffect(() => () => { esRef?.close(); }, [esRef]);
  return <div className="flex flex-col h-full gap-3">
    <Button variant={streaming ? "destructive" : "default"} size="sm" onClick={start} className="self-start gap-2"><Radio className="h-4 w-4" />{streaming ? "Stop Stream" : "Start Live Stream"}</Button>
    <div className="flex-1 border rounded-xl overflow-hidden flex flex-col bg-[#050505]">
      <div className="border-b p-3 bg-muted/50 font-medium text-sm flex items-center gap-2">Events {streaming && <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />}</div>
      <ScrollArea className="flex-1 p-4">
        <div className="flex flex-col gap-1.5 font-mono text-xs">
          {events.length === 0 && <div className="text-muted-foreground text-center py-8">Start the stream to see events</div>}
          {events.map((e, i) => <div key={i} className="flex gap-3 text-[11px]">
            <span className="text-muted-foreground w-16 flex-shrink-0">{e.ts}</span>
            <span className="text-primary flex-shrink-0">{e.kind}</span>
            <span className="text-muted-foreground truncate">{JSON.stringify(e.data).slice(0, 120)}</span>
          </div>)}
        </div>
      </ScrollArea>
    </div>
  </div>;
}

function StatsTab() {
  const [stats, setStats] = useState<any>(null);
  const load = async () => { try { const d = await prosperFetch("/telemetry/stats", { method: "GET" }); setStats(d); } catch {} };
  useEffect(() => { load(); }, []);
  if (!stats) return <div className="flex flex-col items-center justify-center h-full gap-3 text-muted-foreground"><Activity className="h-8 w-8 opacity-20" /><div className="text-sm">Loading stats…</div><Button variant="outline" size="sm" onClick={load}>Load Stats</Button></div>;
  return <div className="grid grid-cols-3 gap-4 auto-rows-min">
    {Object.entries(stats).map(([k, v]) => <Card key={k}><CardContent className="p-4"><div className="text-xs uppercase font-bold tracking-wider text-muted-foreground mb-1">{k.replace(/_/g, " ")}</div><div className="text-2xl font-bold">{typeof v === "object" ? Object.keys(v as object).length : String(v)}</div></CardContent></Card>)}
  </div>;
}
