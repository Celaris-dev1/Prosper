import { useState } from "react";
import { prosperFetch } from "@/lib/prosper";
import { usePersist } from "@/lib/usePersist";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Checkbox } from "@/components/ui/checkbox";
import { toast } from "sonner";
import { Search, Download, Film, ImageIcon, Clock, HardDrive, Trash2, Play } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface BRollResult {
  id: string;
  source: string;
  media_type: string;
  title: string;
  thumb: string;
  download_url: string;
  width?: number;
  height?: number;
  duration_s?: number;
  license: string;
  attribution: string;
}

interface CachedFile {
  filename: string;
  size_bytes: number;
  cached_at: number;
}

export function BRollPage() {
  const [query, setQuery] = usePersist("broll_query", "");
  const [mediaType, setMediaType] = usePersist<"video" | "image" | "both">("broll_mediatype", "video");
  const [orientation, setOrientation] = usePersist<"landscape" | "portrait" | "square" | "any">("broll_orient", "landscape");
  const [usePexels, setUsePexels] = usePersist("broll_pexels", true);
  const [usePixabay, setUsePixabay] = usePersist("broll_pixabay", true);
  const [results, setResults] = usePersist<BRollResult[]>("broll_results", []);
  const [cached, setCached] = usePersist<CachedFile[]>("broll_cache", []);
  const [loading, setLoading] = useState(false);
  const [cacheLoading, setCacheLoading] = useState(false);
  const [downloading, setDownloading] = useState<Set<string>>(new Set());

  const search = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const sources = [];
      if (usePexels) sources.push("pexels");
      if (usePixabay) sources.push("pixabay");
      if (sources.length === 0) { toast.error("Select at least one source"); return; }
      const res = await prosperFetch("/broll/search", {
        method: "POST",
        body: JSON.stringify({ query: query.trim(), media_type: mediaType, orientation, sources, per_page: 20 }),
      });
      setResults(res.results || []);
      toast.success(`Found ${res.total} results`);
    } catch {}
    finally { setLoading(false); }
  };

  const downloadAsset = async (r: BRollResult) => {
    setDownloading((prev) => new Set(prev).add(r.id));
    try {
      await prosperFetch("/broll/download", {
        method: "POST",
        body: JSON.stringify({ asset_id: r.id, url: r.download_url }),
      });
      toast.success("Download started — check Cache tab");
    } catch {}
    finally { setDownloading((prev) => { const n = new Set(prev); n.delete(r.id); return n; }); }
  };

  const loadCache = async () => {
    setCacheLoading(true);
    try {
      const res = await prosperFetch("/broll/cache");
      setCached(res.files || []);
    } catch {}
    finally { setCacheLoading(false); }
  };

  const deleteCache = async (filename: string) => {
    try {
      await prosperFetch(`/broll/cache/${filename}`, { method: "DELETE" });
      setCached((prev) => prev.filter((f) => f.filename !== filename));
      toast.success("Deleted");
    } catch {}
  };

  return (
    <div className="flex flex-col h-full gap-4">
      <div className="flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-48 space-y-1">
          <Label className="text-xs text-muted-foreground">Search Topic</Label>
          <div className="flex gap-2">
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && search()}
              placeholder="e.g. Japanese soccer team training drills"
              className="font-mono text-sm"
            />
            <Button onClick={search} disabled={loading || !query.trim()}>
              {loading ? <span className="animate-spin">⟳</span> : <Search className="w-4 h-4" />}
            </Button>
          </div>
        </div>
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Type</Label>
          <Select value={mediaType} onValueChange={(v: any) => setMediaType(v)}>
            <SelectTrigger className="w-28"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="video"><Film className="w-3 h-3 inline mr-1" />Video</SelectItem>
              <SelectItem value="image"><ImageIcon className="w-3 h-3 inline mr-1" />Image</SelectItem>
              <SelectItem value="both">Both</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Orientation</Label>
          <Select value={orientation} onValueChange={(v: any) => setOrientation(v)}>
            <SelectTrigger className="w-32"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="landscape">Landscape</SelectItem>
              <SelectItem value="portrait">Portrait</SelectItem>
              <SelectItem value="square">Square</SelectItem>
              <SelectItem value="any">Any</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="flex gap-4 items-center pb-1">
          <label className="flex items-center gap-1.5 text-sm cursor-pointer">
            <Checkbox checked={usePexels} onCheckedChange={(v) => setUsePexels(!!v)} />
            Pexels
          </label>
          <label className="flex items-center gap-1.5 text-sm cursor-pointer">
            <Checkbox checked={usePixabay} onCheckedChange={(v) => setUsePixabay(!!v)} />
            Pixabay
          </label>
        </div>
      </div>

      <Tabs defaultValue="results" className="flex-1 flex flex-col min-h-0">
        <TabsList className="self-start">
          <TabsTrigger value="results">Results {results.length > 0 && `(${results.length})`}</TabsTrigger>
          <TabsTrigger value="cache" onClick={loadCache}>Cache {cached.length > 0 && `(${cached.length})`}</TabsTrigger>
        </TabsList>

        <TabsContent value="results" className="flex-1 min-h-0 mt-3">
          <ScrollArea className="h-full">
            {results.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-48 text-muted-foreground opacity-40">
                <Film className="w-10 h-10 mb-3" />
                <p className="text-sm">Search for royalty-free B-roll above</p>
                <p className="text-xs mt-1">Pexels + Pixabay — free to use commercially</p>
              </div>
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 pr-2">
                <AnimatePresence>
                  {results.map((r, i) => (
                    <motion.div
                      key={r.id}
                      initial={{ opacity: 0, scale: 0.95 }}
                      animate={{ opacity: 1, scale: 1 }}
                      transition={{ delay: i * 0.03 }}
                      className="group relative bg-card border rounded-xl overflow-hidden hover:border-primary/50 transition-colors"
                    >
                      <div className="relative aspect-video bg-muted">
                        {r.thumb ? (
                          <img src={r.thumb} alt={r.title} className="w-full h-full object-cover" />
                        ) : (
                          <div className="w-full h-full flex items-center justify-center text-muted-foreground">
                            {r.media_type === "video" ? <Play className="w-6 h-6" /> : <ImageIcon className="w-6 h-6" />}
                          </div>
                        )}
                        <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => downloadAsset(r)}
                            disabled={downloading.has(r.id)}
                            className="text-xs"
                          >
                            <Download className="w-3 h-3 mr-1" />
                            {downloading.has(r.id) ? "Saving..." : "Cache"}
                          </Button>
                        </div>
                        {r.duration_s && (
                          <span className="absolute bottom-1 right-1 bg-black/80 text-white text-xs px-1 rounded font-mono">
                            {r.duration_s}s
                          </span>
                        )}
                      </div>
                      <div className="p-2 space-y-1">
                        <p className="text-xs text-muted-foreground truncate">{r.attribution}</p>
                        <div className="flex gap-1 flex-wrap">
                          <Badge variant="outline" className="text-[10px] px-1 py-0">{r.source}</Badge>
                          <Badge variant="outline" className="text-[10px] px-1 py-0">{r.license}</Badge>
                          {r.width && <Badge variant="outline" className="text-[10px] px-1 py-0">{r.width}px</Badge>}
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            )}
          </ScrollArea>
        </TabsContent>

        <TabsContent value="cache" className="flex-1 min-h-0 mt-3">
          <ScrollArea className="h-full">
            {cacheLoading ? (
              <div className="text-center text-muted-foreground text-sm py-12">Loading cache...</div>
            ) : cached.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-48 text-muted-foreground opacity-40">
                <HardDrive className="w-10 h-10 mb-3" />
                <p className="text-sm">No cached assets yet</p>
              </div>
            ) : (
              <div className="space-y-2 pr-2">
                {cached.map((f) => (
                  <div key={f.filename} className="flex items-center justify-between bg-card border rounded-lg px-4 py-3">
                    <div className="flex items-center gap-3">
                      <HardDrive className="w-4 h-4 text-muted-foreground" />
                      <div>
                        <p className="text-sm font-mono">{f.filename}</p>
                        <p className="text-xs text-muted-foreground">
                          {(f.size_bytes / 1024 / 1024).toFixed(1)} MB · {new Date(f.cached_at * 1000).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <Button variant="ghost" size="icon" className="h-7 w-7 text-destructive hover:text-destructive" onClick={() => deleteCache(f.filename)}>
                      <Trash2 className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </ScrollArea>
        </TabsContent>
      </Tabs>
    </div>
  );
}
