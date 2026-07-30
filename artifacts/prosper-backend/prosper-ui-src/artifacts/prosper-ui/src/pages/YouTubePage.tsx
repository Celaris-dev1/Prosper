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
import { Youtube, TrendingUp, Type, ImageIcon } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

function ResultPane({ result }: { result: any }) {
  if (!result) return <div className="text-muted-foreground text-center py-16 text-sm">Run an action to see results</div>;
  if (typeof result === "string") return <MarkdownRenderer content={result} />;
  const text = result.analysis || result.summary || result.titles || result.concepts || result.ideas;
  if (text) return <MarkdownRenderer content={typeof text === "string" ? text : JSON.stringify(text, null, 2)} />;
  return <pre className="text-xs whitespace-pre-wrap">{JSON.stringify(result, null, 2)}</pre>;
}

export function YouTubePage() {
  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex items-center gap-2">
        <Youtube className="h-5 w-5 text-primary" />
        <h2 className="font-semibold">YouTube</h2>
        <span className="text-sm text-muted-foreground ml-1">— Video analysis, outlier research, and viral title generation</span>
      </div>
      <Tabs defaultValue="analyze" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start"><TabsTrigger value="analyze">Analyze Video</TabsTrigger><TabsTrigger value="outliers">Find Outliers</TabsTrigger><TabsTrigger value="titles">Viral Titles</TabsTrigger><TabsTrigger value="thumbnails">Thumbnails</TabsTrigger></TabsList>
        <TabsContent value="analyze" className="flex-1 mt-0 min-h-0"><AnalyzeTab /></TabsContent>
        <TabsContent value="outliers" className="flex-1 mt-0 min-h-0"><OutliersTab /></TabsContent>
        <TabsContent value="titles" className="flex-1 mt-0 min-h-0"><TitlesTab /></TabsContent>
        <TabsContent value="thumbnails" className="flex-1 mt-0 min-h-0"><ThumbnailsTab /></TabsContent>
      </Tabs>
    </div>
  );
}

function AnalyzeTab() {
  const [url, setUrl] = useState(""); const [question, setQuestion] = useState(""); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!url) { toast.error("URL required"); return; } setLoading(true); try { const r = await prosperFetch("/youtube/analyze", { method: "POST", body: JSON.stringify({ url, question: question || undefined }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2">
    <div className="space-y-2"><Label>YouTube URL</Label><Input value={url} onChange={e => setUrl(e.target.value)} placeholder="https://youtube.com/watch?v=…" /></div>
    <div className="space-y-2"><Label>Question (optional)</Label><Textarea value={question} onChange={e => setQuestion(e.target.value)} placeholder="Why did this video go viral? What's the hook?" className="min-h-[80px]" /></div>
    <Button onClick={handle} disabled={loading} className="gap-2"><Youtube className="h-4 w-4" />{loading ? "Analyzing…" : "Analyze Video"}</Button>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Video Analysis</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}

function OutliersTab() {
  const [topic, setTopic] = useState(""); const [maxResults, setMaxResults] = useState("10"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!topic) { toast.error("Topic required"); return; } setLoading(true); try { const r = await prosperFetch("/youtube/outliers", { method: "POST", body: JSON.stringify({ topic, max_results: parseInt(maxResults) }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2">
    <p className="text-sm text-muted-foreground">Find videos that outperform their channel average — the outliers worth studying.</p>
    <div className="space-y-2"><Label>Topic / Niche</Label><Input value={topic} onChange={e => setTopic(e.target.value)} placeholder="AI productivity tools" /></div>
    <div className="space-y-2"><Label>Max Results</Label><Input type="number" value={maxResults} onChange={e => setMaxResults(e.target.value)} /></div>
    <Button onClick={handle} disabled={loading} className="gap-2"><TrendingUp className="h-4 w-4" />{loading ? "Searching…" : "Find Outliers"}</Button>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Outlier Videos</div><ScrollArea className="flex-1 p-4">
    {!result && <div className="text-muted-foreground text-center py-16 text-sm">Search for outlier videos</div>}
    {result && <div className="flex flex-col gap-3">{(result.outliers || result.videos || [result]).map((v: any, i: number) => <Card key={i}><CardContent className="p-3">
      <div className="font-medium text-sm mb-1 line-clamp-2">{v.title}</div>
      <div className="flex gap-2 text-xs text-muted-foreground flex-wrap">
        {v.views && <Badge variant="outline">{Number(v.views).toLocaleString()} views</Badge>}
        {v.outlier_ratio && <Badge variant="outline">{v.outlier_ratio}× avg</Badge>}
        {v.channel && <span>{v.channel}</span>}
      </div>
      {v.reason && <div className="text-xs text-muted-foreground mt-1">{v.reason}</div>}
    </CardContent></Card>)}</div>}
  </ScrollArea></div></div>;
}

function TitlesTab() {
  const [topic, setTopic] = useState(""); const [count, setCount] = useState("10"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!topic) { toast.error("Topic required"); return; } setLoading(true); try { const r = await prosperFetch("/youtube/viral-titles", { method: "POST", body: JSON.stringify({ topic, count: parseInt(count) }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2">
    <div className="space-y-2"><Label>Topic</Label><Input value={topic} onChange={e => setTopic(e.target.value)} placeholder="How I built a $10k MRR SaaS in 30 days" /></div>
    <div className="space-y-2"><Label>Number of Titles</Label><Input type="number" value={count} onChange={e => setCount(e.target.value)} /></div>
    <Button onClick={handle} disabled={loading} className="gap-2"><Type className="h-4 w-4" />{loading ? "Generating…" : "Generate Titles"}</Button>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Viral Title Ideas</div><ScrollArea className="flex-1 p-4">
    {!result && <div className="text-muted-foreground text-center py-16 text-sm">Generate viral title ideas</div>}
    {result && <div className="flex flex-col gap-2">{(result.titles || [result]).map((t: any, i: number) => <div key={i} className="border border-border rounded-lg px-4 py-3 text-sm hover:bg-muted cursor-pointer" onClick={() => navigator.clipboard.writeText(typeof t === "string" ? t : t.title)}>{typeof t === "string" ? t : t.title}</div>)}</div>}
  </ScrollArea></div></div>;
}

function ThumbnailsTab() {
  const [topic, setTopic] = useState(""); const [count, setCount] = useState("5"); const [loading, setLoading] = useState(false); const [result, setResult] = useState<any>(null);
  const handle = async () => { if (!topic) { toast.error("Topic required"); return; } setLoading(true); try { const r = await prosperFetch("/youtube/viral-thumbnails", { method: "POST", body: JSON.stringify({ topic, count: parseInt(count) }) }); setResult(r); } catch {} setLoading(false); };
  return <div className="flex gap-6 h-full"><div className="w-72 flex-shrink-0 flex flex-col gap-4 pt-2">
    <div className="space-y-2"><Label>Topic</Label><Input value={topic} onChange={e => setTopic(e.target.value)} placeholder="AI productivity hacks" /></div>
    <div className="space-y-2"><Label>Concepts</Label><Input type="number" value={count} onChange={e => setCount(e.target.value)} /></div>
    <Button onClick={handle} disabled={loading} className="gap-2"><ImageIcon className="h-4 w-4" />{loading ? "Generating…" : "Generate Concepts"}</Button>
  </div><div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card"><div className="border-b p-3 bg-muted/50 font-medium text-sm">Thumbnail Concepts</div><ScrollArea className="flex-1 p-4"><ResultPane result={result} /></ScrollArea></div></div>;
}
