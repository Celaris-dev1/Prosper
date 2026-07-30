import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { RadioTower, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { StatusDot } from "@/components/StatusDot";

export function MasterPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <RadioTower className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Master</h2>
        <span className="text-sm text-muted-foreground ml-1">— Distributed node registry and mission dispatcher</span>
      </div>
      <Tabs defaultValue="nodes" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="nodes">Nodes</TabsTrigger><TabsTrigger value="register">Register Node</TabsTrigger><TabsTrigger value="dispatch">Dispatch Mission</TabsTrigger></TabsList>
        <TabsContent value="nodes" className="flex-1 mt-0 min-h-0"><NodesTab /></TabsContent>
        <TabsContent value="register" className="flex-1 mt-0 min-h-0"><RegisterTab /></TabsContent>
        <TabsContent value="dispatch" className="flex-1 mt-0 min-h-0"><DispatchTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function NodesTab() {
  const [nodes, setNodes] = useState<any[]>([]);
  const load = async () => { try { const d = await prosperFetch("/master/nodes", { method: "GET" }); setNodes(d.nodes || d || []); } catch {} };
  useEffect(() => { load(); }, []);
  return <div className="flex flex-col gap-3 h-full">
    <Button variant="outline" size="sm" onClick={load} className="self-start gap-1.5"><RefreshCw className="h-3.5 w-3.5" />Refresh</Button>
    <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
      <div className="border-b p-3 bg-muted/50 font-medium text-sm">Registered Nodes ({nodes.length})</div>
      <ScrollArea className="flex-1 p-4">
        {nodes.length === 0 && <div className="text-muted-foreground text-center py-16 text-sm">No nodes registered</div>}
        <div className="grid grid-cols-2 gap-3">
          {nodes.map((n, i) => <Card key={i}><CardContent className="p-3">
            <div className="flex items-center gap-2 mb-2">
              <StatusDot status={n.status === "online" ? "online" : "offline"} />
              <span className="font-medium text-sm truncate">{n.name || n.node_id}</span>
              <Badge variant="outline" className="ml-auto">{n.role || n.mission_type || "worker"}</Badge>
            </div>
            {n.url && <div className="text-xs text-muted-foreground truncate">{n.url}</div>}
            {n.capabilities && <div className="flex flex-wrap gap-1 mt-1.5">{n.capabilities.map((c: string) => <span key={c} className="text-[10px] bg-muted px-1.5 py-0.5 rounded">{c}</span>)}</div>}
          </CardContent></Card>)}
        </div>
      </ScrollArea>
    </div>
  </div>;
}

function RegisterTab() {
  const [name, setName] = useState(""); const [url, setUrl] = useState(""); const [capabilities, setCapabilities] = useState("build,research"); const [loading, setLoading] = useState(false);
  const handle = async () => {
    if (!name || !url) { toast.error("Name and URL required"); return; }
    setLoading(true);
    try {
      await prosperFetch("/master/register", { method: "POST", body: JSON.stringify({ name, url, capabilities: capabilities.split(",").map(c => c.trim()).filter(Boolean) }) });
      toast.success("Node registered");
      setName(""); setUrl("");
    } catch {}
    setLoading(false);
  };
  return <div className="max-w-sm flex flex-col gap-4 pt-2">
    <p className="text-sm text-muted-foreground">Register a Prosper instance as a worker node in the master cluster.</p>
    <div className="space-y-2"><Label>Node Name</Label><Input value={name} onChange={e => setName(e.target.value)} placeholder="prosper-worker-us-east-1" /></div>
    <div className="space-y-2"><Label>URL</Label><Input value={url} onChange={e => setUrl(e.target.value)} placeholder="http://10.0.0.2:8000" /></div>
    <div className="space-y-2"><Label>Capabilities (comma-separated)</Label><Input value={capabilities} onChange={e => setCapabilities(e.target.value)} placeholder="build,research,code" /></div>
    <Button onClick={handle} disabled={loading}>{loading ? "Registering…" : "Register Node"}</Button>
  </div>;
}

function DispatchTab() {
  const [goal, setGoal] = useState(""); const [missionType, setMissionType] = useState("build"); const [callbackUrl, setCallbackUrl] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => {
    if (!goal) { toast.error("Goal required"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/master/dispatch", { method: "POST", body: JSON.stringify({ goal, mission_type: missionType, callback_url: callbackUrl || undefined }) });
      setResult(r); toast.success("Mission dispatched");
    } catch {}
    setLoading(false);
  };
  return <div className="flex gap-6 h-full">
    <div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2">
      <div className="space-y-2"><Label>Mission Goal</Label><Textarea value={goal} onChange={e => setGoal(e.target.value)} placeholder="Build a REST API for a todo app" className="min-h-[100px]" /></div>
      <div className="space-y-2"><Label>Mission Type</Label><Input value={missionType} onChange={e => setMissionType(e.target.value)} placeholder="build, research, code…" /></div>
      <div className="space-y-2"><Label>Callback URL (optional)</Label><Input value={callbackUrl} onChange={e => setCallbackUrl(e.target.value)} placeholder="https://myapp.com/webhook" /></div>
      <Button onClick={handle} disabled={loading}>{loading ? "Dispatching…" : "Dispatch Mission"}</Button>
    </div>
    <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
      <div className="border-b p-3 bg-muted/50 font-medium text-sm">Dispatch Result</div>
      <ScrollArea className="flex-1 p-4">
        {!result ? <div className="text-muted-foreground text-center py-16 text-sm">Dispatch a mission to see result</div> : <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>}
      </ScrollArea>
    </div>
  </div>;
}
