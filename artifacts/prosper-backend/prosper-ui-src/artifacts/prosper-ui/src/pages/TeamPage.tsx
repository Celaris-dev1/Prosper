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
import { Users, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";
import { StatusDot } from "@/components/StatusDot";

export function TeamPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Users className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Team Network</h2>
        <span className="text-sm text-muted-foreground ml-1">— Multi-instance coordination and knowledge sharing</span>
      </div>
      <Tabs defaultValue="status" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="status">Status</TabsTrigger><TabsTrigger value="register">Register</TabsTrigger><TabsTrigger value="search">Search</TabsTrigger><TabsTrigger value="share">Share</TabsTrigger><TabsTrigger value="delegate">Delegate</TabsTrigger></TabsList>
        <TabsContent value="status" className="flex-1 mt-0 min-h-0"><StatusTab /></TabsContent>
        <TabsContent value="register" className="flex-1 mt-0 min-h-0"><RegisterTab /></TabsContent>
        <TabsContent value="search" className="flex-1 mt-0 min-h-0"><SearchTab /></TabsContent>
        <TabsContent value="share" className="flex-1 mt-0 min-h-0"><ShareTab /></TabsContent>
        <TabsContent value="delegate" className="flex-1 mt-0 min-h-0"><DelegateTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function StatusTab() {
  const [status, setStatus] = useState<any>(null); const [instances, setInstances] = useState<any[]>([]);
  const load = async () => { try { const [s, i] = await Promise.all([prosperFetch("/team/status", { method: "GET" }), prosperFetch("/team/instances", { method: "GET" })]); setStatus(s); setInstances(i.instances || i || []); } catch {} };
  useEffect(() => { load(); }, []);
  return <div className="flex gap-6 h-full"><div className="w-64 flex-shrink-0 flex flex-col gap-3">{status && <Card><CardContent className="p-4 flex flex-col gap-2"><div className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Team Status</div><div className="flex items-center gap-2"><StatusDot status={status.online ? "online" : "offline"} /><span className="text-sm">{status.online ? "Online" : "Offline"}</span></div>{status.instance_count !== undefined && <div className="text-sm text-muted-foreground">{status.instance_count} instance{status.instance_count !== 1 ? "s" : ""}</div>}</CardContent></Card>}<Button variant="outline" onClick={load} className="gap-2"><RefreshCw className="h-4 w-4" />Refresh</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Instances</div><ScrollArea className="flex-1 p-4"><div className="flex flex-col gap-3">{instances.length === 0 && <div className="text-muted-foreground text-center py-8 text-sm">No instances registered</div>}{instances.map((inst, i) => <Card key={i}><CardContent className="p-3 flex items-center gap-3"><StatusDot status={inst.status === "online" ? "online" : "offline"} /><div className="flex-1 min-w-0"><div className="font-medium text-sm truncate">{inst.name || inst.id}</div><div className="text-xs text-muted-foreground">{inst.url}</div></div><Badge variant="outline">{inst.role || "worker"}</Badge></CardContent></Card>)}</div></ScrollArea></div></div>;
}

function RegisterTab() {
  const [name, setName] = useState(""); const [url, setUrl] = useState(""); const [role, setRole] = useState("worker"); const [loading, setLoading] = useState(false);
  const handle = async () => { if (!name || !url) { toast.error("Name and URL required"); return; } setLoading(true); try { await prosperFetch("/team/register", { method: "POST", body: JSON.stringify({ name, url, role }) }); toast.success("Instance registered"); setName(""); setUrl(""); } catch {} setLoading(false); };
  return <div className="max-w-sm flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Instance Name</Label><Input value={name} onChange={e => setName(e.target.value)} placeholder="prosper-worker-2" /></div><div className="space-y-2"><Label>URL</Label><Input value={url} onChange={e => setUrl(e.target.value)} placeholder="http://192.168.1.100:8000" /></div><div className="space-y-2"><Label>Role</Label><Input value={role} onChange={e => setRole(e.target.value)} placeholder="worker / research / build" /></div><Button onClick={handle} disabled={loading}>{loading ? "Registering…" : "Register Instance"}</Button></div>;
}

function SearchTab() {
  const [query, setQuery] = useState(""); const [loading, setLoading] = useState(false); const [results, setResults] = useState<any[]>([]);
  const handle = async () => { if (!query) return; setLoading(true); try { const r = await prosperFetch("/team/search", { method: "POST", body: JSON.stringify({ query }) }); setResults(r.results || r || []); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Search Team Knowledge</Label><Textarea value={query} onChange={e => setQuery(e.target.value)} placeholder="How do we handle authentication?" className="min-h-[80px]" /></div><Button onClick={handle} disabled={loading}>{loading ? "Searching…" : "Search"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Results</div><ScrollArea className="flex-1 p-4"><div className="flex flex-col gap-3">{results.length === 0 && <div className="text-muted-foreground text-center py-8 text-sm">Search the team knowledge base</div>}{results.map((r, i) => <Card key={i}><CardContent className="p-3"><MarkdownRenderer content={r.content || r.text || JSON.stringify(r)} /></CardContent></Card>)}</div></ScrollArea></div></div>;
}

function ShareTab() {
  const [topic, setTopic] = useState(""); const [content, setContent] = useState(""); const [loading, setLoading] = useState(false);
  const handle = async () => { if (!content) return; setLoading(true); try { await prosperFetch("/team/share", { method: "POST", body: JSON.stringify({ topic, content }) }); toast.success("Knowledge shared with team"); setTopic(""); setContent(""); } catch {} setLoading(false); };
  return <div className="max-w-lg flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Topic</Label><Input value={topic} onChange={e => setTopic(e.target.value)} placeholder="auth-patterns" /></div><div className="space-y-2"><Label>Content</Label><Textarea value={content} onChange={e => setContent(e.target.value)} placeholder="Share knowledge, findings, or code snippets with the team…" className="min-h-[180px]" /></div><Button onClick={handle} disabled={loading}>{loading ? "Sharing…" : "Share Knowledge"}</Button></div>;
}

function DelegateTab() {
  const [targetUrl, setTargetUrl] = useState(""); const [task, setTask] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!targetUrl || !task) { toast.error("Target URL and task required"); return; } setLoading(true); try { const r = await prosperFetch("/team/delegate", { method: "POST", body: JSON.stringify({ target_url: targetUrl, task }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Target Instance URL</Label><Input value={targetUrl} onChange={e => setTargetUrl(e.target.value)} placeholder="http://192.168.1.100:8000" /></div><div className="space-y-2"><Label>Task</Label><Textarea value={task} onChange={e => setTask(e.target.value)} placeholder="Research the top React component libraries" className="min-h-[100px]" /></div><Button onClick={handle} disabled={loading}>{loading ? "Delegating…" : "Delegate Task"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Delegation Result</div><ScrollArea className="flex-1 p-4">{!result ? <div className="text-muted-foreground text-center py-8 text-sm">Delegate a task to another instance</div> : <MarkdownRenderer content={result.result || JSON.stringify(result, null, 2)} />}</ScrollArea></div></div>;
}
