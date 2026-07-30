import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { TestTube2, Play } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

function CodeOutput({ result }: { result: any }) {
  if (!result) return <div className="text-muted-foreground text-center py-16 text-sm">Generate tests to see output</div>;
  const code = result.test_code || result.code || result.script || result.output;
  const lang = result.language || "python";
  return <div className="flex flex-col gap-3">
    {code && <div><div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2">Generated Code</div><MarkdownRenderer content={`\`\`\`${lang}\n${code}\n\`\`\``} /></div>}
    {result.path && <div className="text-xs text-muted-foreground">Saved to: <code className="bg-muted px-1 py-0.5 rounded">{result.path}</code></div>}
    {!code && <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>}
  </div>;
}

function UnitTab() {
  const [projectId, setProjectId] = useState(""); const [filePath, setFilePath] = useState(""); const [spec, setSpec] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !filePath) { toast.error("Project ID and file path required"); return; } setLoading(true); try { const r = await prosperFetch("/qa/generate/unit", { method: "POST", body: JSON.stringify({ project_id: projectId, file_path: filePath, spec: spec || undefined }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div><div className="space-y-2"><Label>File Path</Label><Input value={filePath} onChange={e => setFilePath(e.target.value)} placeholder="src/auth/login.py" /></div><div className="space-y-2"><Label>Spec (optional)</Label><Textarea value={spec} onChange={e => setSpec(e.target.value)} placeholder="Test edge cases for invalid passwords…" className="min-h-[80px]" /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Unit Tests"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Unit Tests</div><ScrollArea className="flex-1 p-4"><CodeOutput result={result} /></ScrollArea></div></div>;
}

function E2ETab() {
  const [url, setUrl] = useState(""); const [spec, setSpec] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!url) { toast.error("URL required"); return; } setLoading(true); try { const r = await prosperFetch("/qa/generate/e2e", { method: "POST", body: JSON.stringify({ url, spec: spec || undefined }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>URL to Test</Label><Input value={url} onChange={e => setUrl(e.target.value)} placeholder="https://myapp.com/login" /></div><div className="space-y-2"><Label>Spec (optional)</Label><Textarea value={spec} onChange={e => setSpec(e.target.value)} placeholder="Test login, dashboard navigation, profile update…" className="min-h-[80px]" /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Playwright E2E"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">E2E Test (Playwright)</div><ScrollArea className="flex-1 p-4"><CodeOutput result={result} /></ScrollArea></div></div>;
}

function LoadTab() {
  const [url, setUrl] = useState(""); const [vus, setVus] = useState("10"); const [duration, setDuration] = useState("30s"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!url) { toast.error("URL required"); return; } setLoading(true); try { const r = await prosperFetch("/qa/generate/load", { method: "POST", body: JSON.stringify({ url, vus: parseInt(vus), duration }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Target URL</Label><Input value={url} onChange={e => setUrl(e.target.value)} placeholder="https://myapp.com/api/search" /></div><div className="space-y-2"><Label>Virtual Users</Label><Input type="number" value={vus} onChange={e => setVus(e.target.value)} /></div><div className="space-y-2"><Label>Duration</Label><Input value={duration} onChange={e => setDuration(e.target.value)} placeholder="30s, 5m, 1h" /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate k6 Load Test"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Load Test (k6)</div><ScrollArea className="flex-1 p-4"><CodeOutput result={result} /></ScrollArea></div></div>;
}

function RunTab() {
  const [projectId, setProjectId] = useState(""); const [testPath, setTestPath] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !testPath) { toast.error("Both fields required"); return; } setLoading(true); try { const r = await prosperFetch("/qa/run", { method: "POST", body: JSON.stringify({ project_id: projectId, test_path: testPath }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="text-xs text-amber-500 bg-amber-500/10 border border-amber-500/20 rounded-lg p-2">Requires PROSPER_ALLOW_QA_RUN=true on the server</div><div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} /></div><div className="space-y-2"><Label>Test Path</Label><Input value={testPath} onChange={e => setTestPath(e.target.value)} placeholder="tests/test_auth.py" /></div><Button onClick={handle} disabled={loading} className="gap-2"><Play className="h-4 w-4" />{loading ? "Running…" : "Run Test"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Test Output</div><ScrollArea className="flex-1 p-4">{!result ? <div className="text-muted-foreground text-center py-8 text-sm">Run a test to see output</div> : <pre className="text-xs whitespace-pre-wrap font-mono">{result.output || JSON.stringify(result, null, 2)}</pre>}</ScrollArea></div></div>;
}

export function QAPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <TestTube2 className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">QA</h2>
        <span className="text-sm text-muted-foreground ml-1">— Generate unit, E2E, and load tests with AI</span>
      </div>
      <Tabs defaultValue="unit" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="unit">Unit Tests</TabsTrigger><TabsTrigger value="e2e">E2E</TabsTrigger><TabsTrigger value="load">Load Test</TabsTrigger><TabsTrigger value="run">Run</TabsTrigger></TabsList>
        <TabsContent value="unit" className="flex-1 mt-0 min-h-0"><UnitTab /></TabsContent>
        <TabsContent value="e2e" className="flex-1 mt-0 min-h-0"><E2ETab /></TabsContent>
        <TabsContent value="load" className="flex-1 mt-0 min-h-0"><LoadTab /></TabsContent>
        <TabsContent value="run" className="flex-1 mt-0 min-h-0"><RunTab /></TabsContent>
      </Tabs>
    </div>
  );
}
