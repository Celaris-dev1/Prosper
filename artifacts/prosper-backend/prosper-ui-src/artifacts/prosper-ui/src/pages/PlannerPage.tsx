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
import { ListTodo, Play, RefreshCw, RotateCcw, ChevronRight } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

function taskStatusBadge(status: string) {
  const variants: Record<string, string> = {
    pending: "text-muted-foreground",
    running: "text-primary",
    completed: "text-green-500",
    failed: "text-destructive",
  };
  return variants[status] || "text-muted-foreground";
}

function PlanListTab() {
  const [plans, setPlans] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/plan/list");
      setPlans(Array.isArray(res) ? res : res.plans || []);
    } catch {}
    setLoading(false);
  };

  useEffect(() => { load(); }, []);

  const runAll = async (planId: string) => {
    setActionLoading(planId + "_all");
    try {
      const r = await prosperFetch(`/plan/run-all/${planId}`, { method: "POST" });
      toast.success("Plan execution started");
      setSelected(r);
      load();
    } catch {}
    setActionLoading("");
  };

  const runNext = async (planId: string) => {
    setActionLoading(planId + "_next");
    try {
      const r = await prosperFetch(`/plan/run/${planId}`, { method: "POST" });
      toast.success("Next task dispatched");
      setSelected(r);
      load();
    } catch {}
    setActionLoading("");
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-72 flex-shrink-0 flex flex-col gap-3">
        <Button variant="outline" size="sm" onClick={load} disabled={loading} className="self-start gap-1.5">
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
        </Button>
        <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
          <div className="border-b p-3 bg-muted/50 font-medium text-sm">Plans ({plans.length})</div>
          <ScrollArea className="flex-1">
            {plans.length === 0 && (
              <div className="p-6 text-center text-sm text-muted-foreground">No plans yet. Create one.</div>
            )}
            {plans.map((p, i) => (
              <div
                key={p.id || i}
                onClick={() => setSelected(p)}
                className={`p-3 border-b cursor-pointer hover:bg-muted/50 transition-colors ${selected?.id === p.id ? "bg-muted" : ""}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium truncate flex-1">{p.goal || p.id}</span>
                  <ChevronRight className="h-3.5 w-3.5 text-muted-foreground shrink-0" />
                </div>
                <div className="flex gap-2 mt-1">
                  <Badge variant="outline" className="text-[10px]">
                    {(p.tasks || []).length} tasks
                  </Badge>
                  {p.status && (
                    <span className={`text-[10px] font-semibold ${taskStatusBadge(p.status)}`}>
                      {p.status}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </ScrollArea>
        </div>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm flex items-center justify-between">
          <span>{selected ? `Plan: ${selected.goal || selected.id}` : "Select a plan"}</span>
          {selected && (
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => runNext(selected.id)} disabled={!!actionLoading} className="gap-1.5 h-7">
                <Play className="h-3 w-3" /> Run Next
              </Button>
              <Button size="sm" onClick={() => runAll(selected.id)} disabled={!!actionLoading} className="gap-1.5 h-7">
                <Play className="h-3 w-3" /> Run All
              </Button>
            </div>
          )}
        </div>
        <ScrollArea className="flex-1 p-4">
          {!selected ? (
            <div className="text-muted-foreground text-center py-16 text-sm">Select a plan to view tasks</div>
          ) : (
            <div className="flex flex-col gap-3">
              {(selected.tasks || []).map((t: any, i: number) => (
                <Card key={t.id || i} className={t.status === "completed" ? "opacity-60" : ""}>
                  <CardContent className="p-3 flex items-start gap-3">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <span className={`text-xs font-bold ${taskStatusBadge(t.status || "pending")}`}>
                          {(t.status || "pending").toUpperCase()}
                        </span>
                        {t.type && <Badge variant="secondary" className="text-[10px]">{t.type}</Badge>}
                      </div>
                      <p className="text-sm">{t.goal || t.description}</p>
                      {t.result && (
                        <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                          {typeof t.result === "string" ? t.result : JSON.stringify(t.result)}
                        </p>
                      )}
                    </div>
                    {t.status === "failed" && (
                      <ReplanButton planId={selected.id} taskId={t.id} onDone={load} />
                    )}
                  </CardContent>
                </Card>
              ))}
              {(!selected.tasks || selected.tasks.length === 0) && (
                <div className="text-center text-muted-foreground py-8 border border-dashed rounded-lg text-sm">
                  No tasks in this plan.
                </div>
              )}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

function ReplanButton({ planId, taskId, onDone }: { planId: string; taskId: string; onDone: () => void }) {
  const [loading, setLoading] = useState(false);
  const replan = async () => {
    setLoading(true);
    try {
      await prosperFetch(`/plan/replan/${planId}/${taskId}`, { method: "POST" });
      toast.success("Task replanned");
      onDone();
    } catch {}
    setLoading(false);
  };
  return (
    <Button size="sm" variant="outline" onClick={replan} disabled={loading} className="shrink-0 gap-1.5 h-7">
      <RotateCcw className="h-3 w-3" /> {loading ? "…" : "Replan"}
    </Button>
  );
}

function CreateTab() {
  const [goal, setGoal] = useState("");
  const [constraints, setConstraints] = useState("");
  const [context, setContext] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handle = async () => {
    if (!goal.trim()) { toast.error("Goal is required"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/plan/create", {
        method: "POST",
        body: JSON.stringify({
          goal,
          constraints: constraints ? constraints.split("\n").filter(Boolean) : [],
          context: context || undefined,
        }),
      });
      setResult(r);
      toast.success("Plan created — switch to Plans tab to run it");
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-80 flex-shrink-0 flex flex-col gap-5 overflow-y-auto pr-2 pb-4">
        <div className="space-y-2">
          <Label>Goal</Label>
          <Textarea
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="Build and deploy a multi-tenant SaaS billing system..."
            className="min-h-[120px] resize-none"
          />
        </div>
        <div className="space-y-2">
          <Label>Constraints (one per line)</Label>
          <Textarea
            value={constraints}
            onChange={(e) => setConstraints(e.target.value)}
            placeholder="Must use Python&#10;No external databases&#10;Target: 48 hours"
            className="min-h-[80px] resize-none"
          />
        </div>
        <div className="space-y-2">
          <Label>Context (optional)</Label>
          <Textarea
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="Relevant background, existing code, prior research..."
            className="min-h-[80px] resize-none"
          />
        </div>
        <Button onClick={handle} disabled={loading || !goal.trim()} className="gap-2">
          <ListTodo className="h-4 w-4" />
          {loading ? "Creating Plan…" : "Create Plan"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Plan Output</div>
        <ScrollArea className="flex-1 p-4">
          {!result ? (
            <div className="text-muted-foreground text-center py-16 text-sm">
              Created plan will appear here.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex gap-3 flex-wrap">
                {result.plan_id && <Badge variant="outline">ID: {result.plan_id}</Badge>}
                {result.phase_count && <Badge variant="secondary">{result.phase_count} phases</Badge>}
                {result.task_count && <Badge variant="secondary">{result.task_count} tasks</Badge>}
              </div>
              {result.plan && <MarkdownRenderer content={result.plan} />}
              {!result.plan && <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>}
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

export function PlannerPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <ListTodo className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Planner</h2>
        <span className="text-sm text-muted-foreground ml-1">— AI task tree planning with auto-dispatch</span>
      </div>
      <Tabs defaultValue="create" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="create">Create Plan</TabsTrigger>
          <TabsTrigger value="plans">Plans</TabsTrigger>
        </TabsList>
        <TabsContent value="create" className="flex-1 mt-0 min-h-0"><CreateTab /></TabsContent>
        <TabsContent value="plans" className="flex-1 mt-0 min-h-0"><PlanListTab /></TabsContent>
      </Tabs>
    </div>
  );
}
