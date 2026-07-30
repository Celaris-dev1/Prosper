import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { MarkdownRenderer } from "@/lib/markdown";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Slider } from "@/components/ui/slider";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { ExternalLink, Search, ChevronDown, ChevronUp } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { CopyButton } from "@/components/CopyButton";

interface Source {
  title: string;
  url: string;
  snippet?: string;
  content?: string;
}

function SourceCard({ source, index }: { source: Source; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const preview = source.content
    ? source.content.slice(0, 300)
    : source.snippet || "";
  const full = source.content || source.snippet || "";
  const hasMore = full.length > 300;

  return (
    <Card>
      <CardContent className="p-4 flex flex-col gap-2">
        <div className="flex justify-between items-start gap-4">
          <div className="flex items-center gap-2 min-w-0">
            <Badge variant="outline" className="shrink-0 text-xs font-mono">{index + 1}</Badge>
            <h5 className="font-medium line-clamp-1 text-sm">{source.title}</h5>
          </div>
          <a href={source.url} target="_blank" rel="noreferrer"
            className="text-muted-foreground hover:text-primary shrink-0">
            <ExternalLink className="h-4 w-4" />
          </a>
        </div>

        <p className="text-xs text-muted-foreground truncate">{source.url}</p>

        {preview && (
          <div className="text-sm text-muted-foreground/90 leading-relaxed">
            <p className="whitespace-pre-wrap break-words">
              {expanded ? full : preview}
              {!expanded && hasMore && "…"}
            </p>
            {hasMore && (
              <button
                onClick={() => setExpanded(v => !v)}
                className="mt-1 flex items-center gap-1 text-xs text-primary hover:underline"
              >
                {expanded ? (
                  <><ChevronUp className="h-3 w-3" /> Show less</>
                ) : (
                  <><ChevronDown className="h-3 w-3" /> Show full content ({full.length.toLocaleString()} chars)</>
                )}
              </button>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export function ResearchPage() {
  const [query, setQuery] = useState("");
  const [depth, setDepth] = useState("quick");
  const [maxSources, setMaxSources] = useState([5]);
  const [synthesize, setSynthesize] = useState(true);
  const [seedUrls, setSeedUrls] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<{ sources: Source[]; summary: string } | null>(null);

  const handleSearch = async () => {
    if (!query) return;
    setLoading(true);
    setResults(null);

    try {
      const urls = seedUrls.split("\n").filter(u => u.trim());
      const payload = {
        query,
        depth,
        max_sources: maxSources[0],
        synthesize,
        seed_urls: urls.length > 0 ? urls : undefined,
      };

      const res = await prosperFetch("/search", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      setResults({
        sources: res.sources || res.raw_sources || [],
        summary: res.summary || res.knowledge_crystal || "",
      });
    } catch (e) {
      // handled by fetch
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full w-full gap-6">
      {/* ── Left panel ─────────────────────────────────────────── */}
      <div className="w-1/3 flex flex-col gap-6 overflow-y-auto pr-2 pb-6">
        <div className="space-y-2">
          <Label>Research Query</Label>
          <Textarea
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleSearch();
            }}
            placeholder="What should Prosper research?"
            className="resize-none"
          />
        </div>

        <div className="space-y-2">
          <Label>Depth</Label>
          <Select value={depth} onValueChange={setDepth}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="quick">Quick</SelectItem>
              <SelectItem value="deep">Deep</SelectItem>
              <SelectItem value="recursive">Recursive</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-4">
          <div className="flex justify-between">
            <Label>Max Sources</Label>
            <span className="text-xs text-muted-foreground">{maxSources[0]}</span>
          </div>
          <Slider
            value={maxSources}
            onValueChange={setMaxSources}
            max={20}
            min={1}
            step={1}
          />
        </div>

        <div className="flex items-center space-x-2 border p-3 rounded-lg">
          <Switch id="synthesize" checked={synthesize} onCheckedChange={setSynthesize} />
          <Label htmlFor="synthesize">Synthesize Results</Label>
        </div>

        {depth === "recursive" && (
          <div className="space-y-2">
            <Label>Seed URLs (One per line)</Label>
            <Textarea
              value={seedUrls}
              onChange={(e) => setSeedUrls(e.target.value)}
              placeholder="https://example.com/..."
              className="resize-none"
            />
          </div>
        )}

        <Button onClick={handleSearch} disabled={loading || !query} className="w-full">
          {loading ? "Researching..." : (
            <><Search className="w-4 h-4 mr-2" /> Start Research</>
          )}
        </Button>
      </div>

      {/* ── Right panel ────────────────────────────────────────── */}
      <div className="flex-1 min-w-0 bg-card border rounded-xl flex flex-col min-h-0">
        <div className="border-b p-3 bg-muted/50 flex items-center justify-between">
          <h3 className="font-semibold text-sm">Results</h3>
          {results?.summary && (
            <CopyButton text={results.summary} />
          )}
        </div>

        <ScrollArea className="flex-1 p-6">
          {loading ? (
            <div className="flex flex-col items-center justify-center h-full text-muted-foreground gap-4 mt-20">
              <span className="relative flex h-4 w-4">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
                <span className="relative inline-flex rounded-full h-4 w-4 bg-primary"></span>
              </span>
              Gathering intelligence…
            </div>
          ) : results ? (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-8 pb-6">

              {/* ── Knowledge Crystal synthesis ─────────────────── */}
              {synthesize && results.summary && (
                <div>
                  <h4 className="font-semibold text-base mb-3 flex items-center gap-2">
                    🔮 Knowledge Crystal
                    <Badge variant="secondary" className="text-xs">AI synthesis</Badge>
                  </h4>
                  <div className="rounded-xl border bg-muted/40 p-5">
                    <MarkdownRenderer content={results.summary} />
                  </div>
                </div>
              )}

              {/* ── Raw sources ─────────────────────────────────── */}
              <div className="space-y-3">
                <h4 className="font-semibold text-base flex items-center gap-2">
                  📄 Source Material
                  <Badge variant="outline" className="text-xs">{results.sources.length} pages scraped</Badge>
                </h4>
                <div className="grid gap-3">
                  {results.sources.map((source, i) => (
                    <SourceCard key={i} source={source} index={i} />
                  ))}
                  {results.sources.length === 0 && (
                    <div className="text-sm text-muted-foreground text-center py-8 border rounded-xl border-dashed">
                      No sources found
                    </div>
                  )}
                </div>
              </div>

            </motion.div>
          ) : (
            <div className="text-muted-foreground text-center mt-20 flex flex-col items-center gap-2">
              <Search className="w-8 h-8 opacity-20" />
              Enter a query to start researching.
            </div>
          )}
        </ScrollArea>
      </div>
    </div>
  );
}
