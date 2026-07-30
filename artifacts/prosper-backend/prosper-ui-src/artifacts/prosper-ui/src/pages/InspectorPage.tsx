import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Microscope, RefreshCw } from "lucide-react";

function InspectPane({ path, title }: { path: string; title: string }) {
  const [data, setData] = useState<any>(null); const [loading, setLoading] = useState(false);
  const load = async () => { setLoading(true); try { const d = await prosperFetch(path, { method: "GET" }); setData(d); } catch {} setLoading(false); };
  useEffect(() => { load(); }, []);
  return <div className="flex flex-col h-full gap-3">
    <Button variant="outline" size="sm" onClick={load} disabled={loading} className="self-start gap-1.5"><RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />Refresh</Button>
    <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
      <div className="border-b p-3 bg-muted/50 font-medium text-sm">{title}</div>
      <ScrollArea className="flex-1 p-4">
        {!data && <div className="text-muted-foreground text-center py-16 text-sm">Loading…</div>}
        {data && <DataView data={data} />}
      </ScrollArea>
    </div>
  </div>;
}

function DataView({ data }: { data: any }) {
  if (Array.isArray(data)) return <div className="flex flex-col gap-2">{data.map((item, i) => <Card key={i}><CardContent className="p-3 text-xs"><pre className="whitespace-pre-wrap">{JSON.stringify(item, null, 2)}</pre></CardContent></Card>)}</div>;
  if (typeof data === "object") {
    const entries = Object.entries(data);
    if (entries.length < 10 && entries.every(([, v]) => typeof v !== "object")) {
      return <div className="grid grid-cols-2 gap-3">{entries.map(([k, v]) => <Card key={k}><CardContent className="p-3"><div className="text-[10px] uppercase font-bold tracking-wider text-muted-foreground mb-1">{k.replace(/_/g, " ")}</div><div className="font-medium text-sm">{String(v)}</div></CardContent></Card>)}</div>;
    }
    return <pre className="text-xs whitespace-pre-wrap font-mono">{JSON.stringify(data, null, 2)}</pre>;
  }
  return <pre className="text-xs">{String(data)}</pre>;
}

export function InspectorPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Microscope className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Inspector</h2>
        <span className="text-sm text-muted-foreground ml-1">— Internal subsystem diagnostics</span>
      </div>
      <Tabs defaultValue="llm" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start flex-wrap h-auto">
          <TabsTrigger value="llm">LLM Calls</TabsTrigger>
          <TabsTrigger value="budget">Budget</TabsTrigger>
          <TabsTrigger value="foreman">Foreman</TabsTrigger>
          <TabsTrigger value="deadlocks">Deadlocks</TabsTrigger>
          <TabsTrigger value="throttle">Throttle</TabsTrigger>
          <TabsTrigger value="trust">API Trust</TabsTrigger>
          <TabsTrigger value="learner">Learner</TabsTrigger>
        </TabsList>
        <TabsContent value="llm" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/llm" title="LLM Call Inspector — recent calls, models, latencies, costs" /></TabsContent>
        <TabsContent value="budget" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/budget" title="Per-job Budget Inspector" /></TabsContent>
        <TabsContent value="foreman" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/foreman" title="Foreman Job Timeline" /></TabsContent>
        <TabsContent value="deadlocks" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/deadlocks" title="Deadlock Wait-for Graph" /></TabsContent>
        <TabsContent value="throttle" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/throttle" title="Outbound HTTP Throttle State" /></TabsContent>
        <TabsContent value="trust" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/api-trust" title="External API Trust Scores" /></TabsContent>
        <TabsContent value="learner" className="flex-1 mt-0 min-h-0"><InspectPane path="/inspect/learner" title="Learning Subsystem Inspector" /></TabsContent>
      </Tabs>
    </div>
  );
}
