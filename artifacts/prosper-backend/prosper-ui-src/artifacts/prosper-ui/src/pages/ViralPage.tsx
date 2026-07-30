import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Flame, Copy } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

function ResultPane({ result, label }: { result: any; label: string }) {
  if (!result) return <div className="text-muted-foreground text-center py-16 text-sm">{label}</div>;
  const text = result.script || result.hook || result.hooks || result.ideas || result.brief || result.analysis || result.output;
  if (text) return <div className="relative"><button onClick={() => { navigator.clipboard.writeText(typeof text === "string" ? text : JSON.stringify(text, null, 2)); toast.success("Copied!"); }} className="absolute top-0 right-0 p-1.5 rounded-md hover:bg-muted text-muted-foreground"><Copy className="h-3.5 w-3.5" /></button><MarkdownRenderer content={typeof text === "string" ? text : JSON.stringify(text, null, 2)} /></div>;
  return <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>;
}

export function ViralPage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Flame className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">Viral Content</h2>
        <span className="text-sm text-muted-foreground ml-1">— Scripts, ideas, hooks, and thumbnail briefs</span>
      </div>
      <Tabs defaultValue="script" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="script">Script</TabsTrigger><TabsTrigger value="ideas">Ideas</TabsTrigger><TabsTrigger value="hooks">Hooks</TabsTrigger><TabsTrigger value="thumbnail">Thumbnail</TabsTrigger><TabsTrigger value="analyze">Analyze Script</TabsTrigger></TabsList>
        <TabsContent value="script" className="flex-1 mt-0 min-h-0"><ScriptTab /></TabsContent>
        <TabsContent value="ideas" className="flex-1 mt-0 min-h-0"><IdeasTab /></TabsContent>
        <TabsContent value="hooks" className="flex-1 mt-0 min-h-0"><HooksTab /></TabsContent>
        <TabsContent value="thumbnail" className="flex-1 mt-0 min-h-0"><ThumbnailTab /></TabsContent>
        <TabsContent value="analyze" className="flex-1 mt-0 min-h-0"><AnalyzeTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function ScriptTab() {
  const [topic, setTopic] = useState(""); const [style, setStyle] = useState(""); const [duration, setDuration] = useState("8"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!topic) { toast.error("Topic required"); return; } setLoading(true); try { const r = await prosperFetch("/viral/script", { method: "POST", body: JSON.stringify({ topic, style: style || undefined, duration_minutes: parseFloat(duration) }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Topic</Label><Textarea value={topic} onChange={e => setTopic(e.target.value)} placeholder="I made $50k in 30 days with AI automation" className="min-h-[80px]" /></div><div className="space-y-2"><Label>Style</Label><Input value={style} onChange={e => setStyle(e.target.value)} placeholder="Educational, storytelling, controversial…" /></div><div className="space-y-2"><Label>Duration (minutes)</Label><Input type="number" value={duration} onChange={e => setDuration(e.target.value)} /></div><Button onClick={handle} disabled={loading} className="gap-2"><Flame className="h-4 w-4" />{loading ? "Writing…" : "Generate Script"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Viral Script</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} label="Generate a viral video script" /></ScrollArea></div></div>;
}

function IdeasTab() {
  const [niche, setNiche] = useState(""); const [count, setCount] = useState("10"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!niche) { toast.error("Niche required"); return; } setLoading(true); try { const r = await prosperFetch("/viral/ideas", { method: "POST", body: JSON.stringify({ niche, count: parseInt(count) }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Niche</Label><Input value={niche} onChange={e => setNiche(e.target.value)} placeholder="AI tools, coding tutorials, SaaS growth…" /></div><div className="space-y-2"><Label>Ideas Count</Label><Input type="number" value={count} onChange={e => setCount(e.target.value)} /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Ideas"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Viral Ideas</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} label="Generate viral content ideas" /></ScrollArea></div></div>;
}

function HooksTab() {
  const [topic, setTopic] = useState(""); const [count, setCount] = useState("10"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!topic) { toast.error("Topic required"); return; } setLoading(true); try { const r = await prosperFetch("/viral/hooks", { method: "POST", body: JSON.stringify({ topic, count: parseInt(count) }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Topic</Label><Textarea value={topic} onChange={e => setTopic(e.target.value)} placeholder="How I automated my entire business with AI" className="min-h-[80px]" /></div><div className="space-y-2"><Label>Count</Label><Input type="number" value={count} onChange={e => setCount(e.target.value)} /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Hooks"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Opening Hooks</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} label="Generate scroll-stopping hooks" /></ScrollArea></div></div>;
}

function ThumbnailTab() {
  const [title, setTitle] = useState(""); const [niche, setNiche] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!title) { toast.error("Title required"); return; } setLoading(true); try { const r = await prosperFetch("/viral/thumbnail", { method: "POST", body: JSON.stringify({ title, niche: niche || undefined }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><div className="space-y-2"><Label>Video Title</Label><Input value={title} onChange={e => setTitle(e.target.value)} placeholder="I built a $10k/mo AI SaaS in 7 days" /></div><div className="space-y-2"><Label>Niche</Label><Input value={niche} onChange={e => setNiche(e.target.value)} placeholder="SaaS, productivity, AI…" /></div><Button onClick={handle} disabled={loading}>{loading ? "Generating…" : "Generate Thumbnail Brief"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Thumbnail Brief</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} label="Generate thumbnail concept" /></ScrollArea></div></div>;
}

function AnalyzeTab() {
  const [script, setScript] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!script) { toast.error("Paste a script"); return; } setLoading(true); try { const r = await prosperFetch("/viral/analyze-script", { method: "POST", body: JSON.stringify({ script }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2"><p className="text-sm text-muted-foreground">Analyze a video script for viral potential, pacing, and improvement suggestions.</p><div className="space-y-2"><Label>Script</Label><Textarea value={script} onChange={e => setScript(e.target.value)} placeholder="Paste your script here…" className="min-h-[200px]" /></div><Button onClick={handle} disabled={loading}>{loading ? "Analyzing…" : "Analyze Virality"}</Button></div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Virality Analysis</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} label="Paste a script and analyze" /></ScrollArea></div></div>;
}
