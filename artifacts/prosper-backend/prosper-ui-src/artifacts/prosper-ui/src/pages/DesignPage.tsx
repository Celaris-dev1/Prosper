import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Palette } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

function ResultPane({ result }: { result: any }) {
  if (!result) return <div className="text-muted-foreground text-center py-16 text-sm">Run an action to see output</div>;
  const code = result.code || result.component_code || result.tailwind_config || result.css;
  const lang = result.language || "typescript";
  if (code) return <MarkdownRenderer content={`\`\`\`${lang}\n${code}\n\`\`\``} />;
  return <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>;
}

export function DesignPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Palette className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Design</h2>
        <span className="text-sm text-muted-foreground ml-1">— Design tokens, component generation, and scaffolding</span>
      </div>
      <Tabs defaultValue="tokens" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="tokens">Tokens</TabsTrigger><TabsTrigger value="scaffold">Scaffold</TabsTrigger><TabsTrigger value="component">Component</TabsTrigger></TabsList>
        <TabsContent value="tokens" className="flex-1 mt-0 min-h-0"><TokensTab /></TabsContent>
        <TabsContent value="scaffold" className="flex-1 mt-0 min-h-0"><ScaffoldTab /></TabsContent>
        <TabsContent value="component" className="flex-1 mt-0 min-h-0"><ComponentTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function TokensTab() {
  const [projectId, setProjectId] = useState(""); const [vibe, setVibe] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !vibe) { toast.error("Both fields required"); return; } setLoading(true); try { const r = await prosperFetch("/design/tokens", { method: "POST", body: JSON.stringify({ project_id: projectId, vibe }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2">
    <p className="text-sm text-muted-foreground">Regenerate design tokens (colors, fonts, spacing) from a vibe description.</p>
    <div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div>
    <div className="space-y-2"><Label>Vibe</Label><Textarea value={vibe} onChange={e => setVibe(e.target.value)} placeholder="Dark, modern, minimal. Deep blue-purple gradients, sharp corners, monospace accents." className="min-h-[100px]" /></div>
    <Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Regenerate Tokens"}</Button>
    <div className="grid grid-cols-3 gap-2">{["Dark minimal", "Vibrant SaaS", "Clean corporate", "Cyberpunk", "Warm editorial", "Glassmorphism"].map(v => <button key={v} onClick={() => setVibe(v)} className="text-xs border border-border rounded-md px-2 py-1.5 hover:bg-muted transition-colors text-muted-foreground">{v}</button>)}</div>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Design Tokens</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function ScaffoldTab() {
  const [projectId, setProjectId] = useState(""); const [vibe, setVibe] = useState(""); const [overwrite, setOverwrite] = useState(false); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !vibe) { toast.error("Both fields required"); return; } setLoading(true); try { const r = await prosperFetch("/design/scaffold", { method: "POST", body: JSON.stringify({ project_id: projectId, vibe, overwrite }) }); setResult(r); toast.success("Design scaffold applied"); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2">
    <p className="text-sm text-muted-foreground">Install design tokens + base component library into a project.</p>
    <div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div>
    <div className="space-y-2"><Label>Vibe</Label><Textarea value={vibe} onChange={e => setVibe(e.target.value)} placeholder="Minimalist dark dashboard with purple accents" className="min-h-[80px]" /></div>
    <label className="flex items-center gap-2 cursor-pointer"><input type="checkbox" checked={overwrite} onChange={e => setOverwrite(e.target.checked)} /><span className="text-sm">Overwrite existing tokens</span></label>
    <Button onClick={handle} disabled={loading}>{loading ? "Scaffolding…" : "Apply Design Scaffold"}</Button>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Result</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function ComponentTab() {
  const [projectId, setProjectId] = useState(""); const [name, setName] = useState(""); const [description, setDescription] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!projectId || !name || !description) { toast.error("All fields required"); return; } setLoading(true); try { const r = await prosperFetch("/design/component", { method: "POST", body: JSON.stringify({ project_id: projectId, component_name: name, description }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-80 flex-shrink-0 flex flex-col gap-4 pt-2">
    <p className="text-sm text-muted-foreground">Generate a single component using the project's design tokens.</p>
    <div className="space-y-2"><Label>Project ID</Label><Input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="my-saas-app" /></div>
    <div className="space-y-2"><Label>Component Name</Label><Input value={name} onChange={e => setName(e.target.value)} placeholder="PricingCard" /></div>
    <div className="space-y-2"><Label>Description</Label><Textarea value={description} onChange={e => setDescription(e.target.value)} placeholder="A pricing card with plan name, price, feature list, and CTA button. Highlight the Pro tier." className="min-h-[100px]" /></div>
    <Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Component"}</Button>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Component Code</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}
