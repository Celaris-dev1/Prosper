import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Database, Play, Download, RefreshCw } from "lucide-react";
import { toast } from "sonner";

export function DatabasePage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Database className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Database</h2>
        <span className="text-sm text-muted-foreground ml-1">— Schema migrations, backups, and status</span>
      </div>
      <Tabs defaultValue="init" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="init">Init Schema</TabsTrigger>
          <TabsTrigger value="migrate">New Migration</TabsTrigger>
          <TabsTrigger value="apply">Apply Migrations</TabsTrigger>
          <TabsTrigger value="status">Status</TabsTrigger>
          <TabsTrigger value="backup">Backup</TabsTrigger>
        </TabsList>
        <TabsContent value="init" className="flex-1 mt-0 min-h-0"><InitTab /></TabsContent>
        <TabsContent value="migrate" className="flex-1 mt-0 min-h-0"><MigrateTab /></TabsContent>
        <TabsContent value="apply" className="flex-1 mt-0 min-h-0"><ApplyTab /></TabsContent>
        <TabsContent value="status" className="flex-1 mt-0 min-h-0"><StatusTab /></TabsContent>
        <TabsContent value="backup" className="flex-1 mt-0 min-h-0"><BackupTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function ResultPane({ result }: { result: any }) {
  if (!result) return <div className="text-muted-foreground text-center py-16 text-sm">Run an action to see results</div>;
  return <pre className="text-xs whitespace-pre-wrap font-mono">{JSON.stringify(result, null, 2)}</pre>;
}

function InitTab() {
  const [projectId, setProjectId] = useState(""); const [brief, setBrief] = useState(""); const [dsn, setDsn] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !brief) { toast.error("Project ID and brief required"); return; } setLoading(true); try { const r = await prosperFetch("/database/init", { method: "POST", body: JSON.stringify({ project_id: projectId, brief, dsn: dsn || undefined }) }); setResult(r); toast.success("Schema initialized"); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>Schema Brief</Label><Textarea value={brief} onChange={e => setBrief(e.target.value)} placeholder="Users with email/password auth, posts with tags, comments with threading…" className="min-h-[120px]" /></div><div className="space-y-2"><Label>DSN (optional override)</Label><Input value={dsn} onChange={e => setDsn(e.target.value)} placeholder="postgresql://user:pass@host/db" /></div><Button onClick={handle} disabled={loading}>{loading ? "Initializing…" : "Init Schema"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Migration SQL</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function MigrateTab() {
  const [projectId, setProjectId] = useState(""); const [change, setChange] = useState(""); const [dsn, setDsn] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !change) { toast.error("Project ID and change description required"); return; } setLoading(true); try { const r = await prosperFetch("/database/migrate/new", { method: "POST", body: JSON.stringify({ project_id: projectId, change_description: change, dsn: dsn || undefined }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>Change Description</Label><Textarea value={change} onChange={e => setChange(e.target.value)} placeholder="Add a subscription_tier column to users table with default 'free'" className="min-h-[100px]" /></div><div className="space-y-2"><Label>DSN (optional)</Label><Input value={dsn} onChange={e => setDsn(e.target.value)} placeholder="postgresql://…" /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Migration"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Migration File</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function ApplyTab() {
  const [projectId, setProjectId] = useState(""); const [dsn, setDsn] = useState(""); const [dryRun, setDryRun] = useState(false); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId) { toast.error("Project ID required"); return; } setLoading(true); try { const r = await prosperFetch("/database/migrate", { method: "POST", body: JSON.stringify({ project_id: projectId, dsn: dsn || undefined, dry_run: dryRun }) }); setResult(r); toast.success(dryRun ? "Dry run complete" : "Migrations applied"); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>DSN</Label><Input value={dsn} onChange={e => setDsn(e.target.value)} placeholder="postgresql://…" /></div><label className="flex items-center gap-2 cursor-pointer"><input type="checkbox" checked={dryRun} onChange={e => setDryRun(e.target.checked)} className="rounded" /><span className="text-sm">Dry run only</span></label><Button onClick={handle} disabled={loading} className="gap-2"><Play className="h-4 w-4" />{loading ? "Applying…" : "Apply Migrations"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Result</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function StatusTab() {
  const [projectId, setProjectId] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId) return; setLoading(true); try { const r = await prosperFetch(`/database/status/${encodeURIComponent(projectId)}`, { method: "GET" }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><Button onClick={handle} disabled={loading} className="gap-2"><RefreshCw className="h-4 w-4" />{loading ? "Loading…" : "Get Status"}</Button>{result && <div className="flex flex-col gap-2"><div className="text-sm"><span className="text-muted-foreground">Applied: </span><Badge variant="outline">{result.applied?.length || 0}</Badge></div><div className="text-sm"><span className="text-muted-foreground">Pending: </span><Badge variant={result.pending?.length > 0 ? "destructive" : "outline"}>{result.pending?.length || 0}</Badge></div></div>}</div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Migration Status</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function BackupTab() {
  const [projectId, setProjectId] = useState(""); const [dsn, setDsn] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId) { toast.error("Project ID required"); return; } setLoading(true); try { const r = await prosperFetch("/database/backup", { method: "POST", body: JSON.stringify({ project_id: projectId, dsn: dsn || undefined }) }); setResult(r); toast.success("Backup created"); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>DSN (optional)</Label><Input value={dsn} onChange={e => setDsn(e.target.value)} placeholder="postgresql://…" /></div><Button onClick={handle} disabled={loading} className="gap-2"><Download className="h-4 w-4" />{loading ? "Backing up…" : "Create Backup"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Backup Result</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}
