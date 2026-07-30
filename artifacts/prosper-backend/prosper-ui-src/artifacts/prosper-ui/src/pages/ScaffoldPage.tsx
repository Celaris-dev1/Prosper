import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { FolderPlus, Settings2, FileCode } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

export function ScaffoldPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <FolderPlus className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Scaffold</h2>
        <span className="text-sm text-muted-foreground ml-1">— Create and configure full project scaffolds</span>
      </div>
      <Tabs defaultValue="create" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="create">Create Project</TabsTrigger><TabsTrigger value="env">Setup Env</TabsTrigger><TabsTrigger value="files">Generate Files</TabsTrigger></TabsList>
        <TabsContent value="create" className="flex-1 mt-0 min-h-0"><CreateTab /></TabsContent>
        <TabsContent value="env" className="flex-1 mt-0 min-h-0"><EnvTab /></TabsContent>
        <TabsContent value="files" className="flex-1 mt-0 min-h-0"><FilesTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function CreateTab() {
  const [name, setName] = useState(""); const [description, setDescription] = useState(""); const [stack, setStack] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!name || !description) { toast.error("Name and description required"); return; } setLoading(true); try { const r = await prosperFetch("/scaffold/create", { method: "POST", body: JSON.stringify({ name, description, stack: stack || undefined }) }); setResult(r); toast.success("Project scaffolded"); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4"><div className="space-y-2"><Label>Project Name</Label><Input value={name} onChange={e => setName(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>Description</Label><Textarea value={description} onChange={e => setDescription(e.target.value)} placeholder="A SaaS that helps teams track…" className="min-h-[100px]" /></div><div className="space-y-2"><Label>Stack (optional)</Label><Input value={stack} onChange={e => setStack(e.target.value)} placeholder="FastAPI + React + PostgreSQL" /></div><Button onClick={handle} disabled={loading} className="gap-2"><FolderPlus className="h-4 w-4" />{loading ? "Scaffolding…" : "Create Scaffold"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Output</div><ScrollArea className="flex-1 p-4">{!result ? <div className="text-muted-foreground text-center py-16 text-sm">Create a project to see the scaffold</div> : <MarkdownRenderer content={result.plan || result.output || JSON.stringify(result, null, 2)} />}</ScrollArea></div></div>;
}

function EnvTab() {
  const [projectId, setProjectId] = useState(""); const [requirements, setRequirements] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId) { toast.error("Project ID required"); return; } setLoading(true); try { const r = await prosperFetch("/scaffold/setup_env", { method: "POST", body: JSON.stringify({ project_id: projectId, requirements: requirements || undefined }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>Requirements (optional)</Label><Textarea value={requirements} onChange={e => setRequirements(e.target.value)} placeholder="postgres, redis, stripe…" className="min-h-[80px]" /></div><Button onClick={handle} disabled={loading} className="gap-2"><Settings2 className="h-4 w-4" />{loading ? "Setting up…" : "Setup Environment"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Environment Setup</div><ScrollArea className="flex-1 p-4">{!result ? <div className="text-muted-foreground text-center py-16 text-sm">Run env setup to configure services</div> : <MarkdownRenderer content={result.output || JSON.stringify(result, null, 2)} />}</ScrollArea></div></div>;
}

function FilesTab() {
  const [projectId, setProjectId] = useState(""); const [specs, setSpecs] = useState(`[{"path": "README.md", "description": "Project readme with setup instructions"}]`); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId) { toast.error("Project ID required"); return; } let parsed; try { parsed = JSON.parse(specs); } catch { toast.error("Invalid JSON in specs"); return; } setLoading(true); try { const r = await prosperFetch(`/scaffold/generate_files?project_id=${encodeURIComponent(projectId)}`, { method: "POST", body: JSON.stringify(parsed) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>File Specs (JSON array)</Label><Textarea value={specs} onChange={e => setSpecs(e.target.value)} className="min-h-[180px] font-mono text-xs" /></div><Button onClick={handle} disabled={loading} className="gap-2"><FileCode className="h-4 w-4" />{loading ? "Generating…" : "Generate Files"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Generated Files</div><ScrollArea className="flex-1 p-4">{!result ? <div className="text-muted-foreground text-center py-16 text-sm">Specify file specs and generate</div> : <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>}</ScrollArea></div></div>;
}
