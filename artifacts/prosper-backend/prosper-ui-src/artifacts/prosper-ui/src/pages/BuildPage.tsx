import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Switch } from "@/components/ui/switch";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Clock, Hammer, Play, CheckCircle2, CircleDashed, AlertCircle } from "lucide-react";
import { toast } from "sonner";
import { StatusDot } from "@/components/StatusDot";

export function BuildPage() {
  return (
    <div className="flex flex-col h-full w-full">
      <Tabs defaultValue="tasks" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start mb-4">
          <TabsTrigger value="tasks">Autonomous Tasks</TabsTrigger>
          <TabsTrigger value="foreman">Foreman Factory</TabsTrigger>
          <TabsTrigger value="planner">Planner (PM)</TabsTrigger>
        </TabsList>

        <TabsContent value="tasks" className="flex-1 mt-0 min-h-0">
          <TasksTab />
        </TabsContent>
        <TabsContent value="foreman" className="flex-1 mt-0 min-h-0">
          <ForemanTab />
        </TabsContent>
        <TabsContent value="planner" className="flex-1 mt-0 min-h-0">
          <PlannerTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function TasksTab() {
  const [goal, setGoal] = useState("");
  const [duration, setDuration] = useState("3600");
  const [priority, setPriority] = useState("normal");
  const [tasks, setTasks] = useState<any[]>([]);

  const fetchTasks = async () => {
    try {
      const res = await prosperFetch("/autonomous/tasks");
      setTasks(Array.isArray(res) ? res : (res?.tasks || []));
    } catch (e) {}
  };

  useEffect(() => {
    fetchTasks();
    const int = setInterval(fetchTasks, 10000);
    return () => clearInterval(int);
  }, []);

  const handleSubmit = async () => {
    if (!goal) return;
    try {
      await prosperFetch("/autonomous/task", {
        method: "POST",
        body: JSON.stringify({ goal, duration: parseInt(duration), priority, constraints: [] })
      });
      toast.success("Task dispatched");
      setGoal("");
      fetchTasks();
    } catch (e) {}
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-1/3 flex flex-col gap-4">
        <div className="space-y-2">
          <Label>Task Goal</Label>
          <Textarea value={goal} onChange={(e) => setGoal(e.target.value)} placeholder="Run a long-lived agent task..." />
        </div>
        <div className="space-y-2">
          <Label>Duration (seconds)</Label>
          <Input type="number" value={duration} onChange={(e) => setDuration(e.target.value)} />
        </div>
        <div className="space-y-2">
          <Label>Priority</Label>
          <Select value={priority} onValueChange={setPriority}>
            <SelectTrigger><SelectValue/></SelectTrigger>
            <SelectContent>
              <SelectItem value="low">Low</SelectItem>
              <SelectItem value="normal">Normal</SelectItem>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="critical">Critical</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <Button onClick={handleSubmit} disabled={!goal}>Dispatch Task</Button>
      </div>
      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
         <div className="border-b p-3 bg-muted/50 font-medium text-sm">Active Tasks</div>
         <ScrollArea className="flex-1 p-4">
           <div className="flex flex-col gap-3">
             {tasks.map(t => (
               <Card key={t.id}>
                 <CardContent className="p-4 flex items-center justify-between gap-4">
                   <div className="flex flex-col gap-1 min-w-0">
                     <span className="font-medium truncate">{t.goal}</span>
                     <div className="flex items-center gap-2 text-xs text-muted-foreground">
                        <StatusDot status={t.status === 'RUNNING' ? 'active' : t.status === 'DONE' ? 'online' : t.status === 'FAILED' ? 'offline' : 'degraded'} />
                        {t.status}
                        <span className="flex items-center"><Clock className="w-3 h-3 mr-1"/> {t.duration}s</span>
                     </div>
                   </div>
                   <Button variant="outline" size="sm">View</Button>
                 </CardContent>
               </Card>
             ))}
             {tasks.length === 0 && <div className="text-muted-foreground text-center py-8 border-dashed border rounded-lg">No active tasks</div>}
           </div>
         </ScrollArea>
      </div>
    </div>
  );
}

function ForemanTab() {
  const [projectName, setProjectName] = useState("");
  const [goal, setGoal] = useState("");
  const [jobs, setJobs] = useState<any[]>([]);
  const [runInstall, setRunInstall] = useState(true);

  const fetchJobs = async () => {
    try {
      const res = await prosperFetch("/foreman/jobs");
      setJobs(Array.isArray(res) ? res : (res?.jobs || []));
    } catch (e) {}
  };

  useEffect(() => {
    fetchJobs();
    const int = setInterval(fetchJobs, 10000);
    return () => clearInterval(int);
  }, []);

  const handleStart = async () => {
    if (!goal || !projectName) return;
    try {
      await prosperFetch("/foreman/start", {
        method: "POST",
        body: JSON.stringify({ goal, project_name: projectName, run_install: runInstall })
      });
      toast.success("Foreman job started");
      fetchJobs();
    } catch (e) {}
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-1/3 flex flex-col gap-4">
        <div className="space-y-2">
          <Label>Project Name</Label>
          <Input value={projectName} onChange={(e) => setProjectName(e.target.value)} placeholder="e.g. acme-crm" />
        </div>
        <div className="space-y-2">
          <Label>Factory Goal</Label>
          <Textarea value={goal} onChange={(e) => setGoal(e.target.value)} placeholder="Build a SaaS that does..." />
        </div>
        <div className="flex items-center space-x-2 border p-3 rounded-lg">
          <Switch id="runInstall" checked={runInstall} onCheckedChange={setRunInstall} />
          <Label htmlFor="runInstall">Run Install & Setup</Label>
        </div>
        <Button onClick={handleStart} disabled={!goal || !projectName}><Hammer className="w-4 h-4 mr-2"/> Start Factory</Button>
      </div>
      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
         <div className="border-b p-3 bg-muted/50 font-medium text-sm">Factory Jobs</div>
         <ScrollArea className="flex-1 p-4">
           <div className="flex flex-col gap-3">
             {jobs.map(j => (
               <Card key={j.id}>
                 <CardContent className="p-4 flex flex-col gap-2">
                    <div className="flex justify-between items-center">
                        <span className="font-medium text-primary">{j.project_name}</span>
                        <Badge variant="outline">{j.status}</Badge>
                    </div>
                    <p className="text-sm truncate text-muted-foreground">{j.goal}</p>
                 </CardContent>
               </Card>
             ))}
             {jobs.length === 0 && <div className="text-muted-foreground text-center py-8 border-dashed border rounded-lg">No active factory jobs</div>}
           </div>
         </ScrollArea>
      </div>
    </div>
  );
}

function PlannerTab() {
  const [brief, setBrief] = useState("");
  const [project, setProject] = useState("");
  const [tree, setTree] = useState<any>(null);
  
  const handlePlan = async () => {
    if(!brief || !project) return;
    try {
        const res = await prosperFetch("/plan/create", {
            method: "POST",
            body: JSON.stringify({ brief, project_name: project })
        });
        setTree(res);
    } catch(e) {}
  };

  return (
    <div className="flex gap-6 h-full">
      <div className="w-1/3 flex flex-col gap-4">
        <div className="space-y-2">
          <Label>Project Namespace</Label>
          <Input value={project} onChange={(e) => setProject(e.target.value)} />
        </div>
        <div className="space-y-2">
          <Label>Brief</Label>
          <Textarea value={brief} onChange={(e) => setBrief(e.target.value)} className="min-h-[150px]"/>
        </div>
        <Button onClick={handlePlan} disabled={!brief || !project}>Create Task Tree</Button>
      </div>
      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card">
         <div className="border-b p-3 bg-muted/50 font-medium text-sm flex justify-between">
             Task Tree
             {tree && <div className="flex gap-2"><Button size="sm" variant="outline">Run Next</Button><Button size="sm">Run All</Button></div>}
         </div>
         <ScrollArea className="flex-1 p-4">
             {tree ? (
                 <pre className="text-xs">{JSON.stringify(tree, null, 2)}</pre>
             ) : (
                 <div className="text-muted-foreground text-center py-8 border-dashed border rounded-lg h-full flex items-center justify-center">Create a plan to see the task tree</div>
             )}
         </ScrollArea>
      </div>
    </div>
  );
}
