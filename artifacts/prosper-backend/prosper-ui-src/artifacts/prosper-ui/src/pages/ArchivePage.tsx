import { useState, useEffect } from "react";
import { prosperFetch } from "@/lib/prosper";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Archive, RefreshCw, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { MarkdownRenderer } from "@/lib/markdown";

interface Crystal { id: string; title: string; tags: string[]; created_at: string; hook?: string; }

export function ArchivePage() {
  const [title, setTitle] = useState("");
  const [tags, setTags] = useState("");
  const [loading, setLoading] = useState(false);
  const [crystals, setCrystals] = useState<Crystal[]>([]);
  const [selected, setSelected] = useState<Crystal | null>(null);
  const [result, setResult] = useState<any>(null);

  const loadCrystals = async () => {
    try { const d = await prosperFetch("/archive/list", { method: "GET" }); setCrystals(Array.isArray(d) ? d : (d?.crystals || [])); } catch {}
  };
  useEffect(() => { loadCrystals(); }, []);

  const handleArchive = async () => {
    setLoading(true);
    try {
      const res = await prosperFetch("/archive", {
        method: "POST",
        body: JSON.stringify({ title: title || undefined, tags: tags ? tags.split(",").map(t => t.trim()) : [] }),
      });
      setResult(res);
      toast.success("Session archived as Knowledge Crystal");
      setTitle(""); setTags("");
      loadCrystals();
    } catch {}
    setLoading(false);
  };

  return (
    <div className="flex h-full w-full gap-6">
      <div className="w-80 flex-shrink-0 flex flex-col gap-4">
        <div className="flex items-center gap-2 mb-1">
          <Archive className="h-5 w-5 text-primary" />
          <h2 className="font-semibold">Archive</h2>
        </div>
        <p className="text-sm text-muted-foreground">Compress the current session into a reusable Knowledge Crystal stored in memory.</p>

        <div className="space-y-2">
          <Label>Title <span className="text-muted-foreground">(optional)</span></Label>
          <Input value={title} onChange={e => setTitle(e.target.value)} placeholder="AI SaaS research — June 2026" />
        </div>
        <div className="space-y-2">
          <Label>Tags <span className="text-muted-foreground">(comma-separated)</span></Label>
          <Input value={tags} onChange={e => setTags(e.target.value)} placeholder="saas, research, ideas" />
        </div>
        <Button onClick={handleArchive} disabled={loading} className="gap-2">
          <Sparkles className="h-4 w-4" />{loading ? "Archiving…" : "Archive Session"}
        </Button>

        <div className="mt-4 flex items-center justify-between">
          <span className="text-xs uppercase font-bold tracking-wider text-muted-foreground">Knowledge Crystals</span>
          <Button variant="ghost" size="icon" className="h-6 w-6" onClick={loadCrystals}><RefreshCw className="h-3 w-3" /></Button>
        </div>
        <ScrollArea className="flex-1">
          <div className="flex flex-col gap-2">
            {crystals.length === 0 && <div className="text-xs text-muted-foreground text-center py-4">No crystals yet</div>}
            {crystals.map(c => (
              <button key={c.id} onClick={() => { setSelected(c); setResult(null); }} className={`text-left border rounded-lg p-3 transition-colors w-full ${selected?.id === c.id ? "border-primary bg-primary/5" : "border-border hover:bg-muted"}`}>
                <div className="font-medium text-sm truncate">{c.title || "Untitled"}</div>
                {c.hook && <div className="text-[11px] text-muted-foreground mt-0.5 truncate">{c.hook}</div>}
                <div className="flex flex-wrap gap-1 mt-1.5">
                  {(c.tags || []).map(t => <Badge key={t} variant="secondary" className="text-[9px] px-1.5 py-0">{t}</Badge>)}
                </div>
              </button>
            ))}
          </div>
        </ScrollArea>
      </div>

      <div className="flex-1 min-w-0 border rounded-xl overflow-hidden flex flex-col bg-card min-w-0">
        <div className="border-b p-3 bg-muted/50 font-medium text-sm">{selected ? selected.title || "Crystal" : result ? "Archive Result" : "Crystal Viewer"}</div>
        <ScrollArea className="flex-1 p-4">
          {!selected && !result && <div className="text-muted-foreground text-center py-16 text-sm">Archive your session or select a crystal to view</div>}
          {result && (
            <Card><CardContent className="p-4">
              <div className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-3">Knowledge Crystal</div>
              <MarkdownRenderer content={result.crystal || result.summary || JSON.stringify(result, null, 2)} />
            </CardContent></Card>
          )}
          {selected && !result && (
            <div className="flex flex-col gap-3">
              <div className="flex flex-wrap gap-1">{(selected.tags || []).map(t => <Badge key={t} variant="outline">{t}</Badge>)}</div>
              <MarkdownRenderer content={selected.hook || "No preview available."} />
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}
