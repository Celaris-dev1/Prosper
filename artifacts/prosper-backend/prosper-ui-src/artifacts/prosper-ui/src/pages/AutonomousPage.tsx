import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Bot, RefreshCw, Play, StopCircle } from "lucide-react";
import { toast } from "sonner";
import { StatusDot } from "@/components/StatusDot";

function statusColor(s: string) {
  if (s === "completed") return "text-green-500";
  if (s === "failed") return "text-destructive";
  if (s === "running") return "text-primary";
  return "text-muted-foreground";
}

function TasksTab() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/autonomous/tasks");
      setTasks(Array.isArray(res) ? res : res.tasks || []);
    } catch {}
    setLoading(false);
  };

  const cancel = async (id: string) => {
    try {
      await prosperFetch(`/autonomous/tasks/${id}`, { method: "DELETE" });
      toast.success("Task cancelled");
      load();
    } catch {}
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="flex flex-col h-full gap-4">
      <Button variant="outline" size="sm" onClick={load} disabled={loading} className="self-start gap-1.5">
        <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh
      </Button>
      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Autonomous Tasks ({tasks.length})</div>
        <ScrollArea className="flex-1 p-4">
          {tasks.length === 0 && (
            <div className="py-16 text-center text-muted-foreground text-sm border border-dashed rounded-lg">
              No autonomous tasks. Launch one from the New Task tab.
            </div>
          )}
          <div className="flex flex-col gap-3">
            {tasks.map((t, i) => (
              <Card key={t.id || i}>
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <StatusDot status={t.status === "running" ? "active" : t.status === "completed" ? "online" : "offline"} />
                        <span className={`text-xs font-bold uppercase ${statusColor(t.status)}`}>{t.status}</span>
                        <Badge variant="outline" className="text-[10px]">{t.priority || "normal"}</Badge>
                      </div>
                      <p className="text-sm font-medium truncate">{t.goal}</p>
                      {t.current_phase && (
                        <p className="text-xs text-muted-foreground mt-1">Phase: {t.current_phase}</p>
                      )}
                      {t.started_at && (
                        <p className="text-xs text-muted-foreground">Started: {new Date(t.started_at).toLocaleString()}</p>
                      )}
                    </div>
                    {(t.status === "running" || t.status === "pending") && (
                      <Button size="sm" variant="ghost" className="text-destructive shrink-0" onClick={() => cancel(t.id)}>
                        <StopCircle className="h-4 w-4" />
                      </Button>
                    )}
                  </div>
                  {t.result && (
                    <div className="mt-3 p-2 bg-muted/50 rounded text-xs text-muted-foreground line-clamp-3">
                      {typeof t.result === "string" ? t.result : JSON.stringify(t.result)}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </ScrollArea>
      </div>
    </div>
  );
}

function NewTaskTab() {
  const [goal, setGoal] = useState("");
  const [priority, setPriority] = useState("normal");
  const [duration, setDuration] = useState("2");
  const [context, setContext] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handle = async () => {
    if (!goal.trim()) { toast.error("Goal is required"); return; }
    setLoading(true);
    try {
      const r = await prosperFetch("/autonomous/task", {
        method: "POST",
        body: JSON.stringify({
          goal,
          priority,
          duration_hours: parseFloat(duration) || 2,
          context: context || undefined,
        }),
      });
      setResult(r);
      toast.success("Autonomous task launched");
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-80 flex-shrink-0 flex flex-col gap-5 overflow-y-auto pr-2 pb-4">
        <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 text-xs text-amber-400">
          Autonomous mode runs a self-directed agent loop in the background. It breaks the goal into phases and calls /code, /search, /plan, and /qa automatically until done.
        </div>

        <div className="space-y-2">
          <Label>Goal</Label>
          <Textarea
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            placeholder="Build a full REST API for a todo app with auth, CRUD, and Swagger docs..."
            className="min-h-[120px] resize-none"
          />
        </div>

        <div className="space-y-2">
          <Label>Priority</Label>
          <Select value={priority} onValueChange={setPriority}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="low">Low</SelectItem>
              <SelectItem value="normal">Normal</SelectItem>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="critical">Critical</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label>Max Duration (hours)</Label>
          <Input
            type="number"
            value={duration}
            onChange={(e) => setDuration(e.target.value)}
            min="0.5"
            max="24"
            step="0.5"
          />
        </div>

        <div className="space-y-2">
          <Label>Context (optional)</Label>
          <Textarea
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="Additional constraints or relevant background..."
            className="min-h-[80px] resize-none"
          />
        </div>

        <Button onClick={handle} disabled={loading || !goal.trim()} className="gap-2">
          <Play className="h-4 w-4" />
          {loading ? "Launching…" : "Launch Autonomous Task"}
        </Button>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">Launch Result</div>
        <ScrollArea className="flex-1 p-4">
          {!result ? (
            <div className="text-muted-foreground text-center py-16 text-sm">
              Task result will appear here after launch.
            </div>
          ) : (
            <pre className="text-xs whitespace-pre-wrap font-mono">{JSON.stringify(result, null, 2)}</pre>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}

export function AutonomousPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Bot className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Autonomous Agent</h2>
        <span className="text-sm text-muted-foreground ml-1">— Self-directed background task execution</span>
      </div>
      <Tabs defaultValue="new" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="new">New Task</TabsTrigger>
          <TabsTrigger value="tasks">All Tasks</TabsTrigger>
        </TabsList>
        <TabsContent value="new" className="flex-1 mt-0 min-h-0"><NewTaskTab /></TabsContent>
        <TabsContent value="tasks" className="flex-1 mt-0 min-h-0"><TasksTab /></TabsContent>
      </Tabs>
    </div>
  );
}
