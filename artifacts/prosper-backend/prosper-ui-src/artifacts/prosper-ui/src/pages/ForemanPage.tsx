import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Factory, RefreshCw, Play, Trash2, CheckCircle, BarChart2 } from "lucide-react";
import { toast } from "sonner";
import { StatusDot } from "@/components/StatusDot";

function jobStatusVariant(s: string): string {
  if (s === "success" || s === "completed") return "text-green-500";
  if (s === "failed") return "text-destructive";
  if (s === "running" || s === "planning") return "text-primary";
  if (s === "paused") return "text-amber-400";
  return "text-muted-foreground";
}

function JobsTab() {
  const [jobs, setJobs] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/foreman/jobs");
      setJobs(Array.isArray(res) ? res : res.jobs || []);
    } catch {}
    setLoading(false);
  };

  const approve = async (id: string) => {
    try {
      await prosperFetch(`/foreman/jobs/${id}/approve`, { method: "POST" });
      toast.success("Job approved and released");
      load();
    } catch {}
  };

  const cancel = async (id: string) => {
    try {
      await prosperFetch(`/foreman/jobs/${id}`, { method: "DELETE" });
      toast.success("Job cancelled");
      if (selected?.id === id) setSelected(null);
      load();
    } catch {}
  };

  const loadDetail = async (id: string) => {
    try {
      const res = await prosperFetch(`/foreman/jobs/${id}`);
      setSelected(res);
    } catch {}
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-3">
        <Button variant="outline" size="sm" onClick={load} disabled={loading} className="self-start gap-1.5">
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
        </Button>
        <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
          <div className="border-b p-3 bg-muted/50 font-medium text-sm">Jobs ({jobs.length})</div>
          <ScrollArea className="flex-1">
            {jobs.length === 0 && (
              <div className="p-6 text-center text-sm text-muted-foreground">No jobs found. Start one from the New Job tab.</div>
            )}
            {jobs.map((j) => (
              <div
                key={j.id}
                onClick={() => loadDetail(j.id)}
                className={`p-3 border-b cursor-pointer hover:bg-muted/50 transition-colors ${selected?.id === j.id ? "bg-muted" : ""}`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <span className={`text-[10px] font-bold ${jobStatusVariant(j.status)}`}>{j.status?.toUpperCase()}</span>
                </div>
                <p className="text-xs truncate text-muted-foreground">{j.project_name || j.goal?.slice(0, 50)}</p>
                <div className="flex gap-2 mt-1">
                  {j.status === "paused" && (
                    <Button size="sm" variant="outline" className="h-6 text-[10px] gap-1" onClick={(e) => { e.stopPropagation(); approve(j.id); }}>
                      <CheckCircle className="h-3 w-3" /> Approve
                    </Button>
                  )}
                  <Button size="sm" variant="ghost" className="h-6 text-[10px] text-destructive" onClick={(e) => { e.stopPropagation(); cancel(j.id); }}>
                    <Trash2 className="h-3 w-3" />
                  </Button>
                </div>
              </div>
            ))}
          </ScrollArea>
        </div>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">
          {selected ? `Job: ${selected.project_name || selected.id}` : "Select a job"}
        </div>
        <ScrollArea className="flex-1 p-4">
          {!selected ? (
            <div className="text-muted-foreground text-center py-16 text-sm">Select a job to see details</div>
          ) : (
            <div className="space-y-4">
              <div className="flex gap-2 flex-wrap">
                <Badge variant="outline">{selected.status}</Badge>
                {selected.started_at && (
                  <Badge variant="secondary" className="text-[10px]">
                    Started: {new Date(selected.started_at).toLocaleString()}
                  </Badge>
                )}
              </div>

              {selected.goal && (
                <div>
                  <p className="text-xs font-medium text-muted-foreground mb-1">Goal</p>
                  <p className="text-sm">{selected.goal}</p>
                </div>
              )}

              {selected.services && selected.services.length > 0 && (
                <div>
                  <p className="text-xs font-medium text-muted-foreground mb-2">Services</p>
                  <div className="flex flex-col gap-2">
                    {selected.services.map((svc: any, i: number) => (
                      <Card key={i} className="bg-muted/30">
                        <CardContent className="p-3 flex items-center gap-3">
                          <StatusDot status={svc.status === "success" ? "online" : svc.status === "running" ? "active" : "offline"} />
                          <div className="flex-1">
                            <p className="text-sm font-medium">{svc.name}</p>
                            <p className="text-xs text-muted-foreground">{svc.stack || svc.goal?.slice(0, 60)}</p>
                          </div>
                          <Badge variant="outline" className="text-[10px] shrink-0">{svc.status}</Badge>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

function NewJobTab() {
  const [goal, setGoal] = useState("");
  const [projectName, setProjectName] = useState("");
  const [runInstall, setRunInstall] = useState(false);
  const [runSmoke, setRunSmoke] = useState(false);
  const [requireApproval, setRequireApproval] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handle = async () => {
    if (!goal.trim() || !projectName.trim()) { toast.error("Goal and project name are required"); return; }
    if (goal.trim().length < 20) { toast.error("Goal must be at least 20 characters"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/foreman/start", {
        method: "POST",
        body: JSON.stringify({
          goal,
          project_name: projectName,
          run_install: runInstall,
          run_smoke: runSmoke,
          require_approval: requireApproval,
        }),
      });
      setResult(r);
      toast.success(`Foreman job started: ${r.job_id}`);
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-80 flex-shrink-0 flex flex-col gap-5 overflow-y-auto pr-2 pb-4">
        <div className="p-3 rounded-lg bg-primary/5 border border-primary/10 text-xs text-muted-foreground">
          Foreman coordinates <strong className="text-foreground">N parallel Builder workers</strong> to produce a complete multi-service project from a single goal. Each service gets its own worker.
        </div>

        <div className="space-y-2">
          <Label>Project Name</Label>
          <Input
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            placeholder="my-saas-platform"
          />
        </div>

        <div className="space-y-2">
          <Label>Goal (min 20 chars)</Label>
          <Textarea
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="Build a complete SaaS platform with a React frontend, FastAPI backend, PostgreSQL database, and Stripe payments..."
            className="min-h-[140px] resize-none"
          />
        </div>

        <div className="flex items-center justify-between">
          <Label className="text-sm">Run npm/pip install</Label>
          <Switch checked={runInstall} onCheckedChange={setRunInstall} />
        </div>
        <div className="flex items-center justify-between">
          <Label className="text-sm">Run smoke tests</Label>
          <Switch checked={runSmoke} onCheckedChange={setRunSmoke} />
        </div>
        <div className="flex items-center justify-between">
          <div>
            <Label className="text-sm">Require approval</Label>
            <p className="text-xs text-muted-foreground">Pause after planning for review</p>
          </div>
          <Switch checked={requireApproval} onCheckedChange={setRequireApproval} />
        </div>

        <Button onClick={handle} disabled={loading || !goal.trim() || !projectName.trim()} className="gap-2">
          <Play className="h-4 w-4" />
          {loading ? "Starting Job…" : "Start Foreman Job"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Job Launch Result</div>
        <ScrollArea className="flex-1 p-4">
          {!result ? (
            <div className="text-muted-foreground text-center py-16 text-sm">Job details will appear here</div>
          ) : (
            <div className="space-y-3">
              <div className="flex gap-2 flex-wrap">
                <Badge variant="outline">Job ID: {result.job_id}</Badge>
                <Badge variant="secondary">{result.status}</Badge>
              </div>
              {result.approve_url && (
                <p className="text-xs text-amber-400">⚠ Job is paused pending approval. Use the Jobs tab to approve.</p>
              )}
              <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

function WorkersTab() {
  const [workers, setWorkers] = useState<any[]>([]);
  const [metrics, setMetrics] = useState<any>(null);
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);

  const load = async () => {
    try {
      const [w, m] = await Promise.all([
        prosperFetch("/foreman/workers").catch(() => []),
        prosperFetch("/foreman/metrics").catch(() => null),
      ]);
      setWorkers(Array.isArray(w) ? w : w.workers || []);
      setMetrics(m);
    } catch {}
  };

  const register = async () => {
    if (!name.trim() || !url.trim()) { toast.error("Name and URL required"); return; }
    setLoading(true);
    try {
      await prosperFetch("/foreman/workers", {
        method: "POST",
        body: JSON.stringify({ name, url }),
      });
      toast.success("Worker registered");
      setName(""); setUrl("");
      load();
    } catch {}
    setLoading(false);
  };

  const deregister = async (workerName: string) => {
    try {
      await prosperFetch(`/foreman/workers/${workerName}`, { method: "DELETE" });
      toast.success("Worker removed");
      load();
    } catch {}
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-5">
        <div className="space-y-2">
          <Label>Worker Name</Label>
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="prosper-worker-eu-west" />
        </div>
        <div className="space-y-2">
          <Label>Worker URL</Label>
          <Input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="http://10.0.0.5:8000" />
        </div>
        <Button onClick={register} disabled={loading} className="gap-2">
          <Factory className="h-4 w-4" />
          {loading ? "Registering…" : "Register Worker"}
        </Button>

        {metrics && (
          <Card>
            <CardContent className="p-4 space-y-2">
              <p className="text-xs font-medium text-muted-foreground flex items-center gap-2">
                <BarChart2 className="h-3.5 w-3.5" /> Lifetime Metrics
              </p>
              {Object.entries(metrics).map(([k, v]) => (
                <div key={k} className="flex justify-between text-xs">
                  <span className="text-muted-foreground capitalize">{k.replace(/_/g, " ")}</span>
                  <span className="font-mono font-bold">{String(v)}</span>
                </div>
              ))}
            </CardContent>
          </Card>
        )}
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm flex justify-between items-center">
          <span>Registered Workers ({workers.length})</span>
          <Button size="sm" variant="ghost" onClick={load} className="h-7 gap-1.5">
            <RefreshCw className="h-3 w-3" /> Refresh
          </Button>
        </div>
        <ScrollArea className="flex-1 p-4">
          {workers.length === 0 ? (
            <div className="py-12 text-center text-muted-foreground text-sm border border-dashed rounded-lg">
              No workers registered. Register a remote Prosper instance above.
            </div>
          ) : (
            <div className="flex flex-col gap-3">
              {workers.map((w, i) => (
                <Card key={w.name || i}>
                  <CardContent className="p-4 flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3 flex-1 min-w-0">
                      <StatusDot status={w.status === "online" ? "online" : "offline"} />
                      <div className="min-w-0">
                        <p className="font-medium text-sm">{w.name}</p>
                        <p className="text-xs text-muted-foreground truncate">{w.url}</p>
                      </div>
                    </div>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="text-destructive shrink-0"
                      onClick={() => deregister(w.name)}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

export function ForemanPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Factory className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Foreman</h2>
        <span className="text-sm text-muted-foreground ml-1">— Multi-service factory with parallel Builder workers</span>
      </div>
      <Tabs defaultValue="new" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="new">New Job</TabsTrigger>
          <TabsTrigger value="jobs">Jobs</TabsTrigger>
          <TabsTrigger value="workers">Workers</TabsTrigger>
        </TabsList>
        <TabsContent value="new" className="flex-1 mt-0 min-h-0"><NewJobTab /></TabsContent>
        <TabsContent value="jobs" className="flex-1 mt-0 min-h-0"><JobsTab /></TabsContent>
        <TabsContent value="workers" className="flex-1 mt-0 min-h-0"><WorkersTab /></TabsContent>
      </Tabs>
    </div>
  );
}
